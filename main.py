from classifier import load_rules, classify
from kanonymity import report, load_people
from checks import check_input, check_synthetic
from evaluate import evaluate

def classify_one(rules):
    field_name = input("Enter the field name (like birth_date): ")
    scenario = input("Enter the scenario: ")
    scenario = str.strip(scenario)
    scenario = str.lower(scenario)
    error = check_input(field_name, scenario)
    if error != "":
        print(error)
        return
    
    classification = classify(field_name, scenario, rules)
    def show(value):
        if classification[value]=="review":
            return "REVIEW_NEEDED"
        else:
            return classification[value]
    print("-----------------\nRole is: ", show('role'),"\n")
    print("is it sensitive? ", show('sensitive'),"\n")
    print("Reason: ", classification['reason'],"\n")


def main():
    rules = load_rules("data/rules.csv")
    while True:
        choice = input("-----------------\nMenu:\n1 --> Classify\n2 --> k-anonymity\n3 --> run evaluation\n0 --> exit\nYour choice: ").strip()
        print("-----------------")
        if choice == "1":
            classify_one(rules)
        elif choice == "2":
            people = load_people("data/people.csv")
            if check_synthetic(people) == True:
                report("data/people.csv")
            else:
                print("Rejected: data is not synthetic")
        elif choice == "3":
            print("-------------------")
            evaluate("data/test_fields.csv")
            print("-------------------")
        elif choice == "0":
            break
        else:
            print("Invalid choice")

if __name__ == "__main__":
    main()
