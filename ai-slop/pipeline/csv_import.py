import csv


def import_participants(file_path):
    participants = []

    with open(file_path, "r") as file:
        reader = csv.DictReader(file)

        for row in reader:
            participants.append(row)

    return participants