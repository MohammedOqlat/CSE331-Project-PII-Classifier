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

def classify(field_name,scenario, rules):
    cleaned_field_name = clean_name(field_name)
    best_rule = None
    best_score = None

    for line in rules:
        if (line['scenario'] != scenario) and (line['scenario'] != "any"):
            continue
        if keyword_matches(line['keyword'], cleaned_field_name) == False:
            continue
        score = (line['scenario']==scenario, len(line['keyword']))
        if best_rule == None or score > best_score:
            best_rule = line
            best_score = score
    if best_rule == None:
        return {"role": "review", "sensitive": "review", "reason": "No rules matched"}
    else:
        return {"role":best_rule['role'],"sensitive": best_rule['sensitive'], "reason":best_rule['reason']}
    


if __name__ == "__main__":
    rules = load_rules("data/rules.csv")
    print("count = ", len(rules))
    print("rule #1 is : \n",rules[0])
    print(clean_name(" Home Phone "))
    print(keyword_matches("phone","home_phone"))
    print(keyword_matches("phone","telephone"))
    print(keyword_matches("id","paid"))
    print(keyword_matches("national_id","national_id"))
    print(classify("national_id", "university", rules))
    print(classify("department", "healthcare", rules))
    print(classify("department", "university", rules))
    print(classify("Home Phone", "shopping", rules))
    print(classify("xyz", "shopping", rules))