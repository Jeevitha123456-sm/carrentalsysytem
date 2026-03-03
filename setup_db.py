#!/usr/bin/env python
"""
Database setup script to:
1. Add rental_days column to bookings table (if it doesn't exist)
2. Add sample cars with different prices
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
    print("DATABASE SETUP SCRIPT")
    print("=" * 70)

    # Check if rental_days column exists in bookings table
    print("\n[1] Checking bookings table structure...")
    cur.execute("DESCRIBE bookings")
    columns = [col[0] for col in cur.fetchall()]
    
    if 'rental_days' not in columns:
        print("    ⚠ rental_days column NOT found. Adding it...")
        try:
            cur.execute("ALTER TABLE bookings ADD COLUMN rental_days INT DEFAULT 7")
            conn.commit()
            print("    ✓ rental_days column added successfully!")
        except Exception as e:
            print(f"    ✗ Error adding column: {e}")
    else:
        print("    ✓ rental_days column already exists")

    # Add sample cars with different prices
    print("\n[2] Checking and adding sample cars with different prices...")
    
    cars = [
        ('Toyota Fortuner', 'DL01AB5000', 'Available', 'toyota_fortuner.jpg', 3500),
        ('Maruti Swift', 'DL02CD5001', 'Available', 'maruti_swift.jpg', 1500),
        ('Honda City', 'DL03EF5002', 'Available', 'honda_city.jpg', 2000),
        ('Hyundai Creta', 'DL04GH5003', 'Available', 'hyundai_creta.jpg', 2800),
        ('Tata Nexon', 'DL05IJ5004', 'Available', 'tata_nexon.jpg', 1800),
        ('Mahindra XUV500', 'DL06KL5005', 'Available', 'mahindra_xuv500.jpg', 3200),
    ]

    added_count = 0
    for car in cars:
        try:
            # Check if car already exists
            cur.execute("SELECT id FROM cars WHERE car_number=%s", (car[1],))
            if cur.fetchone():
                print(f"    ⚠ {car[0]:25} (already exists)")
            else:
                cur.execute(
                    'INSERT INTO cars(model, car_number, status, image, price_per_day) VALUES(%s,%s,%s,%s,%s)',
                    car
                )
                conn.commit()
                print(f"    ✓ Added: {car[0]:25} - ₹{car[4]}/day")
                added_count += 1
        except MySQLdb.IntegrityError:
            print(f"    ⚠ {car[0]:25} (duplicate car number)")
        except Exception as e:
            print(f"    ✗ Error adding {car[0]}: {e}")

    print("\n" + "=" * 70)
    print(f"✓ Database setup completed!")
    print(f"  - rental_days column: Ready")
    print(f"  - Sample cars added: {added_count}")
    print("=" * 70 + "\n")

    cur.close()
    conn.close()

except MySQLdb.Error as e:
    print(f"\n✗ Database connection error: {e}")
    print("Please make sure MySQL is running and credentials are correct.")
except Exception as e:
    print(f"\n✗ Error: {e}")