
import csv

def load_people(path):
    people = []
    with open(path, "r") as file:
        data = csv.DictReader(file)
        for person in data:
            if person["record_id"] != "":
                people.append(person)
    return people

def class_sizes(rows, columns):
    groups = {}
    for person in rows:
        values = []
        for column in columns:
            values.append(person[column])
        group = tuple(values)
        if group in groups:
            groups[group] = groups[group] + 1
        else:
            groups[group] = 1
    return groups

def k_value(sizes):
    if len(sizes) == 0:
        return 0
    return min(sizes.values())

def unique_count(sizes):
    count = 0
    for size in sizes.values():
        if size == 1:
            count = count + 1
    return count

def report(path):
    people = load_people(path)
    columns_list = [
        ["birth_year"],
        ["birth_year", "gender", "city"]
    ]
    for columns in columns_list:
        sizes = class_sizes(people, columns)
        k = k_value(sizes)
        unique = unique_count(sizes)
        print("Columns:", columns)
        print("Number of groups:", len(sizes))
        print("k value:", k)
        print("Unique people:", unique)
        print("--------------------------")
if __name__ == "__main__":
    report("data/people.csv")
