from classifier import load_rules, classify
from kanonymity import report

def classify_one(rules):
    field_name = input("Enter the field name: ")
    scenario = input("Enter the scenario: ")
    scenario = str.strip(scenario)
    scenario = str.lower(scenario)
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
        choice = input("-----------------\nMenu:\n1 --> Classify\n2 --> k-anonymity\n0 --> exit\nYour choice: ").strip()
        print("-----------------")
        if choice == "1":
            classify_one(rules)
        elif choice == "2":
            report("data/people.csv")
        elif choice == "0":
            break
        else:
            print("Invalid choice")

if __name__ == "__main__":
    main()
