import os
import pandas as pd

from config import OUTPUT_FILE

records=[]


def add_record(data):

    records.append(data)


def save():

    os.makedirs("output",exist_ok=True)

    df=pd.DataFrame(records)

    if len(df):

        df.drop_duplicates(
            subset=["Channel URL"],
            inplace=True
        )

        df.to_excel(
            OUTPUT_FILE,
            index=False
        )

        print(f"Saved {len(df)} channels")