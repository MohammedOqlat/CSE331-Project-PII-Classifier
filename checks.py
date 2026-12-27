# -*- coding: utf-8 -*-
"""
Created on Sat Dec 26 02:19:55 2026

@author: USER
"""

def check_input(field_name, scenario):

    if scenario not in ["university", "healthcare", "shopping"]:
        return "Invalid scenario"

    if field_name == "":
        return "Field name cannot be empty"

    if len(field_name) > 40:
        return "Field name is too long"

    allowed_chars = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_"

    digit_count = 0

    for char in field_name:
        if char not in allowed_chars:
            return "Invalid characters"

        if char in "0123456789":
            digit_count += 1

    if digit_count >= 6:
        return "Too many digits"

    return ""
def check_synthetic(rows):

    for row in rows:
        record_id = row["record_id"]

        if record_id[:4] != "SYN-":
            return False

    return True

if __name__ == "__main__":

    print("Accepted:", check_input("birth_date", "university") == "")

    print("Rejected:", check_input("birth-date", "university"))

    print("Rejected:", check_input("patient123456", "healthcare"))

    rows = [{"record_id": "SYN-001"}]

    print("Synthetic:", check_synthetic(rows))
