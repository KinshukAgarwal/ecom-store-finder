import pandas as pd

path = "./ecom_store.csv"

data = []
count = 0
chunk_size = 50_000
chunks = 21

df = pd.read_csv(path, chunksize=chunk_size)

for chunk in df:
    chunk.to_csv("./cleaned_ecom_store.csv", mode="a", index=False, header = False)