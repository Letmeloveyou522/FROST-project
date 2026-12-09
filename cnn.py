"""1-D CNN classifier with a scikit-learn-like interface (fit / predict_proba / classes_), used by browse_model.py.

Input: the flat feature vector from browse_model.features(), reshaped to (channels, bins), e.g. 8 x 50:
mean, reads, spikes>0.5 ms, spikes>2 ms, spread, median, skew, gradient, each over 0.1 s bins.
Heavy-tailed values are squashed with sign(x) * log1p(|x|) and standardised per channel.
The final layer sees every time position (no global pooling) because WHERE a rise happens matters:
a site opens 2 s into the window.
"""
import numpy as np
import torch
from torch import nn


class _Net(nn.Module):
    def __init__(self, ch, n_bins, n_cls, width=48, drop=0.3):
        super().__init__()
        self.conv = nn.Sequential(
            nn.Conv1d(ch, width, 5, padding=2), nn.BatchNorm1d(width), nn.ReLU(),
            nn.Conv1d(width, width, 5, padding=4, dilation=2), nn.BatchNorm1d(width), nn.ReLU(),
            nn.Conv1d(width, width, 3, padding=4, dilation=4), nn.BatchNorm1d(width), nn.ReLU(),
        )
        self.head = nn.Sequential(nn.Flatten(), nn.Dropout(drop), nn.Linear(width * n_bins, 128), nn.ReLU(),
                                  nn.Dropout(drop), nn.Linear(128, n_cls))

    def forward(self, x):
        return self.head(self.conv(x))


class CNNClassifier:
    def __init__(self, channels=8, epochs=20, batch=256, lr=2e-3, weight_decay=1e-3, seeds=(0, 1, 2),
                 width=48, drop=0.3, device=None):
        self.channels, self.epochs, self.batch, self.lr, self.wd = channels, epochs, batch, lr, weight_decay
        self.seeds, self.width, self.drop = seeds, width, drop
        self.device = device or ('mps' if torch.backends.mps.is_available() else 'cpu')

    def _prep(self, X):
        X = np.sign(X) * np.log1p(np.abs(X))
        return X.reshape(len(X), self.channels, -1).astype(np.float32)

    def fit(self, X, y, sample_weight=None):
        torch.set_num_threads(8)
        self.classes_ = np.array(sorted(set(y)), dtype=object)
        yi = np.searchsorted(self.classes_.astype(str), np.asarray(y).astype(str))
        Z = self._prep(X)
        self.mu = Z.mean((0, 2), keepdims=True)
        self.sd = Z.std((0, 2), keepdims=True) + 1e-6
        Z = (Z - self.mu) / self.sd
        dev = self.device
        Xt, yt = torch.from_numpy(Z).to(dev), torch.from_numpy(yi.astype(np.int64)).to(dev)
        wt = (torch.ones(len(yt)) if sample_weight is None else torch.as_tensor(sample_weight, dtype=torch.float32)).to(dev)
        self.nets = []
        for seed in self.seeds:
            torch.manual_seed(seed)
            rng = np.random.default_rng(seed)
            net = _Net(Z.shape[1], Z.shape[2], len(self.classes_), self.width, self.drop).to(dev)
            opt = torch.optim.AdamW(net.parameters(), lr=self.lr, weight_decay=self.wd)
            steps = self.epochs * int(np.ceil(len(yt) / self.batch))
            sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=self.lr, total_steps=steps)
            net.train()
            for _ in range(self.epochs):
                perm = torch.from_numpy(rng.permutation(len(yt))).to(dev)
                for b in range(0, len(perm), self.batch):
                    i = perm[b:b + self.batch]
                    loss = (nn.functional.cross_entropy(net(Xt[i]), yt[i], reduction='none') * wt[i]).mean()
                    opt.zero_grad(); loss.backward(); opt.step(); sched.step()
            net.eval()
            self.nets.append(net)
        return self

    @torch.no_grad()
    def predict_proba(self, X):
        Z = torch.from_numpy((self._prep(X) - self.mu) / self.sd).to(self.device)
        out = np.zeros((len(Z), len(self.classes_)))
        for net in self.nets:
            for b in range(0, len(Z), 4096):
                out[b:b + 4096] += torch.softmax(net(Z[b:b + 4096]), 1).cpu().numpy()
        return out / len(self.nets)

    def predict(self, X):
        return self.classes_[self.predict_proba(X).argmax(1)]
