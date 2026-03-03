
#!/usr/bin/env python
"""
Script to add name and email columns to bookings table
"""

import MySQLdb

try:
    # Connect to database
    conn = MySQLdb.connect(
        host='localhost',
        user='root',
        passwd='Nous@12345',
        db='car_rentals'
    )
    cur = conn.cursor()

    print("=" * 70)
    print("DATABASE UPDATE SCRIPT")
    print("=" * 70)

    # Check if name and email columns exist in bookings table
    print("\n[1] Checking bookings table structure...")
    cur.execute("DESCRIBE bookings")
    columns = [col[0] for col in cur.fetchall()]
    
    if 'customer_name' not in columns:
        print("    ⚠ customer_name column NOT found. Adding it...")
        try:
            cur.execute("ALTER TABLE bookings ADD COLUMN customer_name VARCHAR(100)")
            conn.commit()
            print("    ✓ customer_name column added successfully!")
        except Exception as e:
            print(f"    ✗ Error adding column: {e}")
    else:
        print("    ✓ customer_name column already exists")

    if 'customer_email' not in columns:
        print("    ⚠ customer_email column NOT found. Adding it...")
        try:
            cur.execute("ALTER TABLE bookings ADD COLUMN customer_email VARCHAR(100)")
            conn.commit()
            print("    ✓ customer_email column added successfully!")
        except Exception as e:
            print(f"    ✗ Error adding column: {e}")
    else:
        print("    ✓ customer_email column already exists")

    print("\n" + "=" * 70)
    print("✓ Database update completed!")
    print("=" * 70 + "\n")

    cur.close()
    conn.close()

except MySQLdb.Error as e:
    print(f"\n✗ Database connection error: {e}")
except Exception as e:
    print(f"\n✗ Error: {e}")