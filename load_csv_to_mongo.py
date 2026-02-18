import pandas as pd
from pymongo import MongoClient

print("Script Started")

# 1️⃣ Read CSV file
print("Step 1: Reading CSV file...")
df = pd.read_csv("data.csv")
print("CSV Loaded Successfully")
print("Rows:", len(df))
print("Columns:", df.columns.tolist())


# 2️⃣ Convert DataFrame to dictionary
print("\nStep 2: Converting DataFrame to dictionary...")
data = df.to_dict(orient="records")
print("Conversion Done")
print("Total records to insert:", len(data))


# 3️⃣ Connect to MongoDB
print("\nStep 3: Connecting to MongoDB...")
client = MongoClient("mongodb://localhost:27017/")
print("MongoClient Created")


# 4️⃣ Create database and collection
print("\nStep 4: Creating database and collection...")
db = client["vehicle_lake"]
collection = db["raw_data"]
print("Database and Collection Ready")


# 5️⃣ Insert data
print("\nStep 5: Inserting data into MongoDB...")
result = collection.insert_many(data)
print("Insert Completed")
print("Inserted IDs:", len(result.inserted_ids))


print("\n CSV data successfully inserted into MongoDB!")
