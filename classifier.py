import csv

def load_rules(path):
    with open(path, "r", encoding="utf-8-sig") as rules_reader:
        rules = csv.DictReader(rules_reader)
        rules_list = []
        for line in rules:
            rules_list.append(line)
        return rules_list

def clean_name(field_name):
    x = field_name
    x = str.strip(x)
    x = str.lower(x)
    x = str.replace(x, " ", "_")
    return x

def keyword_matches(keyword, name):
    edited_keyword = "_" + keyword + "_"
    edited_name = "_" + name + "_"
    if edited_keyword in edited_name :
        return True
    else:
        return False
    



if __name__ == "__main__":
    rules = load_rules("data/rules.csv")
    print("count = ", len(rules))
    print("rule #1 is : \n",rules[0])
    print(clean_name(" Home Phone "))
    print(keyword_matches("phone","home_phone"))
    print(keyword_matches("phone","telephone"))
    print(keyword_matches("id","paid"))
    print(keyword_matches("national_id","national_id"))
