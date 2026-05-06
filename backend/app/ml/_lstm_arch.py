"""PyTorch LSTM Autoencoder architecture (shared between training and inference)."""
import torch
import torch.nn as nn


class LSTMAutoencoder(nn.Module):
    """
    Encoder-Decoder LSTM Autoencoder for sequential anomaly detection.
    High reconstruction error = anomalous sequence.
    """

    def __init__(self, seq_len: int = 96, n_features: int = 1,
                 hidden_dim: int = 64, latent_dim: int = 32):
        super().__init__()
        self.seq_len = seq_len

        # Encoder
        self.encoder_lstm = nn.LSTM(
            input_size=n_features,
            hidden_size=hidden_dim,
            num_layers=2,
            batch_first=True,
            dropout=0.2,
        )
        self.encoder_fc = nn.Linear(hidden_dim, latent_dim)

        # Decoder
        self.decoder_fc = nn.Linear(latent_dim, hidden_dim)
        self.decoder_lstm = nn.LSTM(
            input_size=hidden_dim,
            hidden_size=hidden_dim,
            num_layers=2,
            batch_first=True,
            dropout=0.2,
        )
        self.output_fc = nn.Linear(hidden_dim, n_features)

    def encode(self, x: torch.Tensor) -> torch.Tensor:
        _, (h, _) = self.encoder_lstm(x)
        return self.encoder_fc(h[-1])

    def decode(self, latent: torch.Tensor) -> torch.Tensor:
        h = self.decoder_fc(latent)
        h = h.unsqueeze(1).repeat(1, self.seq_len, 1)
        out, _ = self.decoder_lstm(h)
        return self.output_fc(out)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.decode(self.encode(x))
