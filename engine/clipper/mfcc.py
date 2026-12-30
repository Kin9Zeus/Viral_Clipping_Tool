"""MFCC de 13 coeficientes idéntico a python_speech_features.mfcc (MIT, James Lyons) con solo NumPy.

LR-ASD espera exactamente esas características (ventana 25 ms, paso 10 ms); se reimplementa aquí para no depender
de SciPy ni de un paquete que solo se distribuye como código fuente.
"""
from __future__ import annotations

import math

import numpy as np

_EPS = np.finfo(float).eps


def _hz2mel(hz):
    return 2595 * np.log10(1 + hz / 700.0)


def _mel2hz(mel):
    return 700 * (10 ** (mel / 2595.0) - 1)


def _filterbank(nfilt: int, nfft: int, sr: int) -> np.ndarray:
    pts = np.linspace(_hz2mel(0), _hz2mel(sr / 2), nfilt + 2)
    b = np.floor((nfft + 1) * _mel2hz(pts) / sr)
    fb = np.zeros((nfilt, nfft // 2 + 1))
    for j in range(nfilt):
        for i in range(int(b[j]), int(b[j + 1])):
            fb[j, i] = (i - b[j]) / (b[j + 1] - b[j])
        for i in range(int(b[j + 1]), int(b[j + 2])):
            fb[j, i] = (b[j + 2] - i) / (b[j + 2] - b[j + 1])
    return fb


def _dct2_ortho(n_in: int, n_out: int) -> np.ndarray:
    k = np.arange(n_out)[:, None]
    n = np.arange(n_in)[None, :]
    m = np.sqrt(2.0 / n_in) * np.cos(np.pi * k * (2 * n + 1) / (2 * n_in))
    m[0] *= 1 / np.sqrt(2)
    return m


def mfcc(sig: np.ndarray, sr: int = 16000, winlen: float = 0.025, winstep: float = 0.01, numcep: int = 13,
         nfilt: int = 26, nfft: int = 512, preemph: float = 0.97, ceplifter: int = 22) -> np.ndarray:
    sig = np.asarray(sig, dtype=np.float64)
    sig = np.append(sig[0], sig[1:] - preemph * sig[:-1])
    flen, fstep, slen = int(round(winlen * sr)), int(round(winstep * sr)), len(sig)
    nframes = 1 if slen <= flen else 1 + int(math.ceil((1.0 * slen - flen) / fstep))
    padlen = int((nframes - 1) * fstep + flen)
    sig = np.concatenate((sig, np.zeros(padlen - slen)))
    idx = np.tile(np.arange(flen), (nframes, 1)) + np.tile(np.arange(0, nframes * fstep, fstep), (flen, 1)).T
    pspec = 1.0 / nfft * np.square(np.abs(np.fft.rfft(sig[idx.astype(np.int32)], nfft)))
    energy = np.where(pspec.sum(1) == 0, _EPS, pspec.sum(1))
    feat = pspec @ _filterbank(nfilt, nfft, sr).T
    feat = np.log(np.where(feat == 0, _EPS, feat))
    feat = feat @ _dct2_ortho(nfilt, nfilt).T
    feat = feat[:, :numcep]
    if ceplifter > 0:
        feat = feat * (1 + (ceplifter / 2.0) * np.sin(np.pi * np.arange(numcep) / ceplifter))
    feat[:, 0] = np.log(energy)
    return feat.astype(np.float32)
