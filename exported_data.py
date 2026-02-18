import pandas as pd
from pymongo import MongoClient

print("Script Started")

# 1️⃣ Connect to MongoDB
print("Step 1: Connecting to MongoDB...")
client = MongoClient("mongodb://localhost:27017/")
db = client["vehicle_lake"]
collection = db["raw_data"]
print("Connected Successfully")

# 2️⃣ Fetch data from MongoDB
print("\nStep 2: Fetching data from MongoDB...")
data = list(collection.find())
print("Total records fetched:", len(data))

# 3️⃣ Remove MongoDB _id field (optional but recommended)
for record in data:
    record.pop("_id", None)

# 4️⃣ Convert to DataFrame
print("\nStep 3: Converting to DataFrame...")
df = pd.DataFrame(data)

# 5️⃣ Save to CSV
print("\nStep 4: Saving to CSV...")
df.to_csv("exported_data.csv", index=False)

print("\n MongoDB data successfully exported to CSV!")
