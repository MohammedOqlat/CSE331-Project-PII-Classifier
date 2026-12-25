import csv

def load_rules(path):
    with open(path, "r", encoding="utf-8-sig") as rules_reader:
        rules = csv.DictReader(rules_reader)
        rules_list = []
        for line in rules:
            rules_list.append(line)
        return rules_list

if __name__ =="__main__":
    rules = load_rules("data/rules.csv")
    print("count = ", len(rules))
    print("rule #1 is : \n",rules[0])


