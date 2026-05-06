"""
Seed script — generates synthetic data and loads it into PostgreSQL.
Run after migrations: python -m app.seed_data

This is a SELF-CONTAINED script. It generates the full data pipeline:
  1. Zones + Transformers
  2. Meters (1,000)
  3. Meter Readings (last 6 months, 15-min intervals — sampled for speed)
  4. Anomaly Alerts (inject ~10% anomalous meters)
  5. Forecast Results (24h ahead for all zones)
"""
import asyncio
import logging
import random
import uuid
from datetime import datetime, timedelta, timezone
from math import cos, sin, pi

import numpy as np

logging.basicConfig(level=logging.INFO, format="%(levelname)s │ %(message)s")
logger = logging.getLogger("seed")

# ─── Zone definitions (8 Bengaluru zones) ────────────────────────────────────
ZONES = [
    {"name": "Koramangala",    "code": "KRM", "lat": 12.9352, "lng": 77.6245, "type": "mixed"},
    {"name": "HSR Layout",     "code": "HSR", "lat": 12.9116, "lng": 77.6474, "type": "residential"},
    {"name": "BTM Layout",     "code": "BTM", "lat": 12.9166, "lng": 77.6101, "type": "mixed"},
    {"name": "Whitefield",     "code": "WTF", "lat": 12.9698, "lng": 77.7500, "type": "commercial"},
    {"name": "Jayanagar",      "code": "JNR", "lat": 12.9250, "lng": 77.5938, "type": "residential"},
    {"name": "Electronic City","code": "ELC", "lat": 12.8399, "lng": 77.6770, "type": "industrial"},
    {"name": "Malleshwaram",   "code": "MLW", "lat": 12.9969, "lng": 77.5707, "type": "residential"},
    {"name": "Indiranagar",    "code": "INR", "lat": 12.9784, "lng": 77.6408, "type": "mixed"},
]

CONSUMER_PROFILES = {
    "domestic_small":  {"load_kw": 2.0,  "base_kwh": 0.4,  "tariff": "BJ_LT1"},
    "domestic_medium": {"load_kw": 5.0,  "base_kwh": 0.9,  "tariff": "LT1"},
    "commercial":      {"load_kw": 25.0, "base_kwh": 5.0,  "tariff": "LT2"},
    "industrial":      {"load_kw": 100.0,"base_kwh": 18.0, "tariff": "HT1"},
}

# Bengaluru monthly avg temperature (°C)
TEMP_PROFILE = [22, 24, 27, 30, 28, 24, 23, 23, 24, 24, 22, 21]

# Time-of-day multiplier (0–23h)
TOD_CURVE = {
    0: 0.3, 1: 0.2, 2: 0.2, 3: 0.2, 4: 0.25, 5: 0.35,
    6: 0.65, 7: 0.95, 8: 1.0, 9: 0.85, 10: 0.75, 11: 0.75,
    12: 0.82, 13: 0.78, 14: 0.75, 15: 0.78, 16: 0.85, 17: 0.95,
    18: 1.25, 19: 1.35, 20: 1.20, 21: 1.05, 22: 0.75, 23: 0.55,
}

# Anomaly injection config
ANOMALY_CONFIG = {
    "sudden_drop":    {"factor": 0.25, "prevalence": 0.035},
    "gradual_drift":  {"factor": 0.92, "prevalence": 0.025},  # per-week multiplier
    "load_mismatch":  {"factor": 2.80, "prevalence": 0.018},
    "flat_line":      {"factor": None, "prevalence": 0.012},
    "periodic_bypass":{"factor": 0.0,  "prevalence": 0.010},  # zero at night
}


def _consumption(profile: dict, ts: datetime, noise_std: float = 0.15) -> float:
    """Generate realistic 15-min consumption (kWh)."""
    base = profile["base_kwh"]
    tod = TOD_CURVE.get(ts.hour, 0.5)
    temp = TEMP_PROFILE[ts.month - 1]
    seasonal = 1.0 + max(0, (temp - 25) * 0.07)
    weekend = 1.12 if ts.weekday() >= 5 else 1.0
    val = base * tod * seasonal * weekend
    noise = np.random.normal(0, noise_std * base)
    return float(max(0.02, val + noise))


async def seed():
    from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
    from app.config import settings
    from app.models.zone import Zone, Transformer
    from app.models.meter import Meter, MeterReading
    from app.models.anomaly import AnomalyAlert
    from app.models.forecast import ForecastResult
    from app.ml.ensemble import EnsembleScorer
    from app.database import Base

    engine = create_async_engine(settings.DATABASE_URL, echo=False)
    SessionLocal = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with SessionLocal() as db:
        # ── 1. Check if already seeded ────────────────────────────────────────
        from sqlalchemy import select, func
        count = (await db.execute(select(func.count(Zone.id)))).scalar()
        if count and count > 0:
            logger.info("✅ Database already seeded (%d zones). Skipping.", count)
            return

        logger.info("🌱 Seeding database…")
        np.random.seed(42)
        random.seed(42)

        # ── 2. Create Zones ───────────────────────────────────────────────────
        zone_objs: dict[str, Zone] = {}
        for zd in ZONES:
            risk_score = round(random.uniform(0.1, 0.9), 3)
            risk_level = "critical" if risk_score > 0.75 else "watch" if risk_score > 0.45 else "normal"
            z = Zone(
                id=uuid.uuid4(),
                name=zd["name"], code=zd["code"],
                center_lat=zd["lat"], center_lng=zd["lng"],
                risk_level=risk_level, risk_score=risk_score,
            )
            db.add(z)
            zone_objs[zd["code"]] = z

        await db.flush()
        logger.info("  ✔ %d zones created", len(zone_objs))

        # ── 3. Create Transformers (12–15 per zone) ───────────────────────────
        transformer_objs: list[Transformer] = []
        for zd in ZONES:
            zone = zone_objs[zd["code"]]
            n_transformers = random.randint(10, 15)
            for i in range(n_transformers):
                angle = 2 * pi * i / n_transformers
                dlat = 0.012 * cos(angle) * random.uniform(0.3, 1.0)
                dlng = 0.015 * sin(angle) * random.uniform(0.3, 1.0)
                t = Transformer(
                    id=uuid.uuid4(),
                    zone_id=zone.id,
                    code=f"T-{zd['code']}-{i+1:02d}",
                    capacity_kva=random.choice([100, 160, 250, 400, 630]),
                    lat=zd["lat"] + dlat,
                    lng=zd["lng"] + dlng,
                    current_load_pct=round(random.uniform(45, 95), 1),
                )
                db.add(t)
                transformer_objs.append(t)

        await db.flush()
        logger.info("  ✔ %d transformers created", len(transformer_objs))

        # ── 4. Create Meters (1,000 total) ────────────────────────────────────
        meter_objs: list[Meter] = []
        profile_keys = list(CONSUMER_PROFILES.keys())

        for i in range(1000):
            transformer = random.choice(transformer_objs)
            pkey = random.choices(
                profile_keys, weights=[0.55, 0.25, 0.15, 0.05], k=1
            )[0]
            profile = CONSUMER_PROFILES[pkey]
            consumer_type = "domestic" if "domestic" in pkey else pkey

            dlat = random.uniform(-0.004, 0.004)
            dlng = random.uniform(-0.005, 0.005)

            m = Meter(
                id=uuid.uuid4(),
                transformer_id=transformer.id,
                meter_number=f"BLR-{transformer.code.split('-')[1]}-{i+1:06d}",
                consumer_type=consumer_type,
                tariff_category=profile["tariff"],
                sanctioned_load_kw=profile["load_kw"],
                lat=transformer.lat + dlat,
                lng=transformer.lng + dlng,
                is_active=True,
                installed_at=datetime.now(timezone.utc) - timedelta(days=random.randint(30, 730)),
            )
            db.add(m)
            meter_objs.append(m)

        await db.flush()
        logger.info("  ✔ %d meters created", len(meter_objs))

        # ── 5. Assign anomaly types to ~10% of meters ─────────────────────────
        anomaly_meters: dict[str, str] = {}  # meter_id → anomaly_type
        total_anomaly_count = 0
        for atype, cfg in ANOMALY_CONFIG.items():
            n = int(1000 * cfg["prevalence"])
            chosen = random.sample(
                [m for m in meter_objs if str(m.id) not in anomaly_meters],
                min(n, len(meter_objs) - len(anomaly_meters))
            )
            for m in chosen:
                anomaly_meters[str(m.id)] = atype
            total_anomaly_count += len(chosen)
        logger.info("  ✔ %d meters flagged for anomaly injection", total_anomaly_count)

        # ── 6. Generate readings (last 30 days, hourly for speed) ─────────────
        logger.info("  ⏳ Generating meter readings (this may take 30-60s)…")
        now = datetime.now(timezone.utc)
        start_date = now - timedelta(days=30)

        # Generate readings in batches
        BATCH_SIZE = 500
        reading_batch: list[MeterReading] = []
        total_readings = 0

        # Use hourly intervals (not 15-min) to keep data volume manageable
        timestamps = []
        t = start_date.replace(minute=0, second=0, microsecond=0)
        while t <= now:
            timestamps.append(t)
            t += timedelta(hours=1)

        for meter_idx, meter in enumerate(meter_objs):
            pkey = next(
                k for k, v in CONSUMER_PROFILES.items()
                if v["tariff"] == meter.tariff_category
            ) if meter.tariff_category in [v["tariff"] for v in CONSUMER_PROFILES.values()] else "domestic_small"

            # Find the first matching profile key
            for k, v in CONSUMER_PROFILES.items():
                if v["tariff"] == meter.tariff_category:
                    pkey = k
                    break

            profile = CONSUMER_PROFILES[pkey]
            atype = anomaly_meters.get(str(meter.id))
            anomaly_start = now - timedelta(days=random.randint(5, 25))

            for ts in timestamps:
                base_val = _consumption(profile, ts)

                # Apply anomaly injection
                if atype and ts >= anomaly_start:
                    if atype == "sudden_drop":
                        base_val *= ANOMALY_CONFIG["sudden_drop"]["factor"]
                    elif atype == "gradual_drift":
                        weeks_elapsed = (ts - anomaly_start).days / 7
                        base_val *= (ANOMALY_CONFIG["gradual_drift"]["factor"] ** weeks_elapsed)
                    elif atype == "load_mismatch":
                        base_val *= ANOMALY_CONFIG["load_mismatch"]["factor"]
                    elif atype == "flat_line":
                        base_val = profile["base_kwh"] * 0.8  # fixed value
                    elif atype == "periodic_bypass":
                        if ts.hour >= 22 or ts.hour <= 5:
                            base_val = 0.01

                reading = MeterReading(
                    meter_id=meter.id,
                    reading_time=ts,
                    consumption_kwh=round(float(base_val), 4),
                    voltage=round(random.gauss(230, 3), 1),
                    current_amp=round(base_val / 230 * 1000, 2),
                    power_factor=round(random.gauss(0.92, 0.03), 3),
                    temperature_c=round(TEMP_PROFILE[ts.month - 1] + random.gauss(0, 2), 1),
                    source="synthetic",
                )
                reading_batch.append(reading)
                total_readings += 1

                if len(reading_batch) >= BATCH_SIZE:
                    db.add_all(reading_batch)
                    await db.flush()
                    reading_batch.clear()

            if meter_idx % 100 == 0:
                logger.info("    …%d / 1000 meters processed", meter_idx + 1)

        if reading_batch:
            db.add_all(reading_batch)
            await db.flush()

        logger.info("  ✔ %d readings created", total_readings)

        # ── 7. Create Anomaly Alerts ──────────────────────────────────────────
        scorer = EnsembleScorer()
        alert_count = 0

        for meter in meter_objs:
            atype = anomaly_meters.get(str(meter.id))
            if not atype:
                continue

            # Generate plausible scores based on anomaly type
            if atype == "sudden_drop":
                scores = {"isolation_forest": 0.82, "lstm_ae": 0.91, "energy_balance": 0.88}
            elif atype == "gradual_drift":
                scores = {"isolation_forest": 0.65, "lstm_ae": 0.72, "energy_balance": 0.60}
            elif atype == "load_mismatch":
                scores = {"isolation_forest": 0.78, "lstm_ae": 0.55, "energy_balance": 0.82}
            elif atype == "flat_line":
                scores = {"isolation_forest": 0.90, "lstm_ae": 0.95, "energy_balance": 0.70}
            elif atype == "periodic_bypass":
                scores = {"isolation_forest": 0.75, "lstm_ae": 0.88, "energy_balance": 0.85}
            else:
                scores = {"isolation_forest": 0.60, "lstm_ae": 0.60, "energy_balance": 0.60}

            # Add noise
            for k in scores:
                scores[k] = min(1.0, max(0.0, scores[k] + random.gauss(0, 0.05)))

            composite = scorer.score(scores)
            severity = scorer.classify(composite)

            features = {
                "peer_deviation_zscore": random.uniform(-3.5, -1.5),
                "ratio_1h_24h": random.uniform(0.15, 0.45),
                "sanctioned_load_ratio": random.uniform(0.8, 1.2),
                "recon_error": round(random.uniform(0.05, 0.15), 4),
                "gap_pct": round(random.uniform(0.08, 0.22), 4),
            }

            explanation = scorer.explain(scores, features, transformer_code="T-AUTO")
            explanation["anomaly_type"] = atype

            alert = AnomalyAlert(
                id=uuid.uuid4(),
                meter_id=meter.id,
                detected_at=now - timedelta(days=random.randint(0, 14)),
                score_isolation_forest=round(scores["isolation_forest"], 4),
                score_lstm_ae=round(scores["lstm_ae"], 4),
                score_energy_balance=round(scores["energy_balance"], 4),
                composite_score=round(composite, 4),
                severity=severity,
                anomaly_type=atype,
                explanation={
                    "summary": explanation["summary"],
                    "factors": explanation["factors"],
                },
                status=random.choices(
                    ["open", "investigating", "resolved", "false_positive"],
                    weights=[0.55, 0.20, 0.18, 0.07]
                )[0],
            )
            db.add(alert)
            alert_count += 1

        await db.flush()
        logger.info("  ✔ %d anomaly alerts created", alert_count)

        # ── 8. Generate Forecast Results (next 24h + last 48h with actuals) ───
        forecast_count = 0
        for zone in zone_objs.values():
            # Historical (last 48h) — with actuals
            for h in range(48, 0, -1):
                target = now - timedelta(hours=h)
                base_kwh = random.uniform(800, 2500)
                predicted = round(base_kwh + random.gauss(0, 50), 2)
                actual = round(predicted + random.gauss(0, predicted * 0.05), 2)
                db.add(ForecastResult(
                    id=uuid.uuid4(),
                    zone_id=zone.id,
                    forecast_time=target - timedelta(hours=24),
                    target_time=target,
                    predicted_kwh=predicted,
                    actual_kwh=actual,
                    lower_bound=round(predicted * 0.92, 2),
                    upper_bound=round(predicted * 1.08, 2),
                    confidence=round(random.uniform(0.88, 0.97), 3),
                    attention_weights={
                        "temperature": 0.38,
                        "day_of_week": 0.25,
                        "historical_trend": 0.22,
                        "tariff_slab": 0.15,
                    },
                ))
                forecast_count += 1

            # Future (next 24h)
            base_kwh = random.uniform(800, 2500)
            for h in range(1, 25):
                target = now + timedelta(hours=h)
                tod_factor = TOD_CURVE.get(target.hour, 0.7)
                predicted = round(base_kwh * tod_factor + random.gauss(0, 30), 2)
                db.add(ForecastResult(
                    id=uuid.uuid4(),
                    zone_id=zone.id,
                    forecast_time=now,
                    target_time=target,
                    predicted_kwh=max(50, predicted),
                    actual_kwh=None,
                    lower_bound=round(max(50, predicted) * 0.91, 2),
                    upper_bound=round(max(50, predicted) * 1.09, 2),
                    confidence=round(random.uniform(0.87, 0.96), 3),
                    attention_weights={
                        "temperature": 0.38,
                        "day_of_week": 0.25,
                        "historical_trend": 0.22,
                        "tariff_slab": 0.15,
                    },
                ))
                forecast_count += 1

        await db.flush()
        logger.info("  ✔ %d forecast points created", forecast_count)

        # ── 9. Commit everything ──────────────────────────────────────────────
        await db.commit()
        logger.info("✅ Seeding complete!")
        logger.info("   Zones: %d | Transformers: %d | Meters: 1000 | Readings: %d | Alerts: %d | Forecasts: %d",
                    len(ZONES), len(transformer_objs), total_readings, alert_count, forecast_count)


if __name__ == "__main__":
    asyncio.run(seed())
