"""Sinh tọa độ bằng RNG cục bộ, kho ở hàng 0."""
import numpy as np
from models import Coordinates, DataConfig
from utils.validation import data_config

def generate_points(config: DataConfig) -> Coordinates:
    data_config(config)
    rng = np.random.default_rng(config.seed)
    return np.vstack((np.asarray(config.depot, dtype=np.float64),
                      rng.uniform(config.low, config.high, (config.n_points, 2))))
