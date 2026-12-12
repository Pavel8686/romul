"""
Анализ данных через pandas
"""

import pandas as pd


def process(data):
    """Обрабатывает данные."""
    df = pd.DataFrame(data)
    return df.describe()


if __name__ == "__main__":
    data = {"a": [1, 2, 3], "b": [4, 5, 6]}
    print(process(data))
