import pandas as pd
from sqlalchemy import create_engine
from etlpipeline import run_full_pipeline   # import your pipeline

def load_to_postgres(df: pd.DataFrame):

    engine = create_engine(
        "postgresql+psycopg2://postgres:abc@localhost:5432/vehicle_dw"
    )

    df.to_sql(
        name="vehicle_health_metrics",
        con=engine,
        if_exists="replace",
        index=False
    )

    print("✅ Data successfully loaded into PostgreSQL")


if __name__ == "__main__":

    print("🚀 Starting Full Pipeline")

    df_raw = pd.read_csv("exported_data.csv")

    df_final = run_full_pipeline(df_raw)

    load_to_postgres(df_final)

    print("🏁 End-to-End Pipeline Completed")
