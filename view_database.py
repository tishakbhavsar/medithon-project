"""Quick database viewer"""
import sqlite3

conn = sqlite3.connect('data/insurance_data.db')
cursor = conn.cursor()

print("\n" + "="*60)
print("DATABASE CONTENTS")
print("="*60)

# Tables
cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
print("\nTables:", [row[0] for row in cursor.fetchall()])

# Counts
cursor.execute("SELECT COUNT(*) FROM insurance_plans")
print(f"\nInsurance Plans: {cursor.fetchone()[0]}")

cursor.execute("SELECT insurer_name, plan_name, annual_limit_inr, data_source FROM insurance_plans")
print("\nPlans:")
for row in cursor.fetchall():
    print(f"  - {row[0]} {row[1]}: Rs.{row[2]:,} ({row[3]})")

cursor.execute("SELECT COUNT(*) FROM pdf_documents")
print(f"\nPDF Documents: {cursor.fetchone()[0]}")

cursor.execute("SELECT COUNT(*) FROM formulary_drugs")
print(f"\nFormulary Drugs: {cursor.fetchone()[0]}")

cursor.execute("SELECT category, COUNT(*) FROM formulary_drugs GROUP BY category ORDER BY COUNT(*) DESC")
print("\nDrugs by Category:")
for row in cursor.fetchall():
    print(f"  {row[0]}: {row[1]}")

cursor.execute("SELECT COUNT(*) FROM scraping_logs")
print(f"\nScraping Logs: {cursor.fetchone()[0]}")

cursor.execute("SELECT drug_name, category, tier, prior_auth FROM formulary_drugs LIMIT 10")
print("\nSample Drugs:")
for row in cursor.fetchall():
    pa = "PA" if row[3] else "No PA"
    print(f"  - {row[0]} ({row[1]}) - Tier {row[2]}, {pa}")

print("\n" + "="*60 + "\n")
conn.close()
