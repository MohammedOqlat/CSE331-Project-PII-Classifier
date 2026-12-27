import csv
import os


def precision_recall(expected, predicted, label):
    tp = 0
    fp = 0
    fn = 0
    for i in range(len(expected)):
        actual = expected[i]
        guess = predicted[i]
        if actual == label and guess == label:
            tp += 1
        elif actual != label and guess == label:
            fp += 1
        elif actual == label and guess != label:
            fn += 1
    if tp + fp == 0:
        precision = None
    else:
        precision = tp / (tp + fp)
    if tp + fn == 0:
        recall = None
    else:
        recall = tp / (tp + fn)
    return precision, recall


def evaluate(path):
    from classifier import load_rules, classify
    with open(path, 'r', encoding='utf-8-sig') as file:
        rows = list(csv.DictReader(file))
    rules = load_rules('data/rules.csv')
    expected_roles = []
    predicted_roles = []
    expected_sensitive = []
    predicted_sensitive = []
    for row in rows:
        expected_roles.append(row['role'])
        expected_sensitive.append(row['sensitive'])
        result = classify(row['field_name'], row['scenario'], rules)
        predicted_roles.append(result['role'])
        predicted_sensitive.append(result['sensitive'])

    lines = ['ROLE']
    for label in ['direct', 'quasi', 'none', 'review']:
        precision, recall = precision_recall(expected_roles, predicted_roles, label)
        lines.append(f'{label}: Precision={precision}, Recall={recall}')
    lines.append('SENSITIVE')
    for label in ['yes', 'no', 'review']:
        precision, recall = precision_recall(expected_sensitive, predicted_sensitive, label)
        lines.append(f'{label}: Precision={precision}, Recall={recall}')

    lines.append('Wrong answers:')
    review_count = 0
    for i in range(len(rows)):
        if expected_roles[i] != predicted_roles[i] or expected_sensitive[i] != predicted_sensitive[i]:
            lines.append(f"{rows[i]['field_name']} ({rows[i]['scenario']})")
            lines.append(f'Expected: {expected_roles[i]}, {expected_sensitive[i]}')
            lines.append(f'Predicted: {predicted_roles[i]}, {predicted_sensitive[i]}')
        if predicted_roles[i] == 'review' or predicted_sensitive[i] == 'review':
            review_count += 1
    if len(rows) == 0:
        review_rate = None
    else:
        review_rate = review_count / len(rows)
    lines.append(f'Review rate: {review_rate}')

    os.makedirs('results', exist_ok=True)
    with open('results/evaluation.txt', 'w', encoding='utf-8') as file:
        for line in lines:
            print(line)
            file.write(line + '\n')


if __name__ == '__main__':
    evaluate('data/dev_fields.csv')
