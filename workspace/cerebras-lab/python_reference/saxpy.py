import numpy as np


def saxpy(y: np.ndarray, x: np.ndarray, a: np.float32) -> np.ndarray:
    return a * x + y


if __name__ == "__main__":
    rng = np.random.default_rng(0)
    n = 16
    x = rng.normal(size=n).astype(np.float32)
    y = rng.normal(size=n).astype(np.float32)
    a = np.float32(1.25)
    print(saxpy(y, x, a))
