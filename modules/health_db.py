import json
import csv
import pickle
import os
from datetime import datetime


class HealthRecord:
    """한 사람의 건강정보를 저장하는 클래스."""

    def __init__(self, record_id, name, birth_year, gender,
                 height, weight, bmi=0, status=""):
        self.id = record_id
        self.name = name
        self.birth_year = int(birth_year)
        self.gender = gender
        self.height = float(height)
        self.weight = float(weight)
        self.bmi = float(bmi)
        self.status = status

    def to_dict(self):
        """객체의 정보를 딕셔너리로 변환한다."""
        return {
            "id": self.id,
            "name": self.name,
            "birth_year": self.birth_year,
            "gender": self.gender,
            "height": self.height,
            "weight": self.weight,
            "bmi": self.bmi,
            "status": self.status
        }


class HealthManager:
    """건강정보 목록을 관리하고 파일에 저장하거나 불러온다."""

    def __init__(self, data_file="health_data.json"):
        self.records = []
        self.data_file = data_file
        self.load(data_file)

    def create_id(self):
        """현재 연도와 일련번호를 이용해 식별번호를 만든다."""
        year = str(datetime.now().year)
        number = len(self.records) + 1
        record_id = "P" + year + "-" + str(number).zfill(4)

        # 삭제 등으로 번호가 겹칠 수 있으므로 중복 여부를 확인한다.
        while self.find_record(record_id) is not None:
            number += 1
            record_id = "P" + year + "-" + str(number).zfill(4)

        return record_id

    def add_record(self, record):
        """레코드를 목록에 추가한다."""
        self.records.append(record)

    def find_record(self, record_id):
        """식별번호로 레코드를 찾는다."""
        for record in self.records:
            if record.id == record_id:
                return record
        return None

    def save(self, file_name=None):
        """파일 확장자에 따라 JSON, CSV, TXT, Pickle로 저장한다."""
        if file_name is None:
            file_name = self.data_file

        try:
            # 저장할 폴더가 없으면 만든다.
            folder = os.path.dirname(file_name)
            if folder:
                os.makedirs(folder, exist_ok=True)

            extension = os.path.splitext(file_name)[1].lower()
            data = []

            for record in self.records:
                data.append(record.to_dict())

            if extension == ".json":
                with open(file_name, "w", encoding="utf-8") as file:
                    json.dump(data, file, ensure_ascii=False, indent=4)

            elif extension == ".csv":
                fields = [
                    "id", "name", "birth_year", "gender",
                    "height", "weight", "bmi", "status"
                ]
                with open(file_name, "w", encoding="utf-8-sig",
                          newline="") as file:
                    writer = csv.DictWriter(file, fieldnames=fields)
                    writer.writeheader()
                    writer.writerows(data)

            elif extension == ".txt":
                with open(file_name, "w", encoding="utf-8") as file:
                    for item in data:
                        line = (
                            str(item["id"]) + "," +
                            str(item["name"]) + "," +
                            str(item["birth_year"]) + "," +
                            str(item["gender"]) + "," +
                            str(item["height"]) + "," +
                            str(item["weight"]) + "," +
                            str(item["bmi"]) + "," +
                            str(item["status"])
                        )
                        file.write(line + "\n")

            elif extension == ".pkl":
                with open(file_name, "wb") as file:
                    pickle.dump(self.records, file)

            else:
                print("지원하지 않는 파일 형식입니다.")
                return False

            return True

        except (OSError, ValueError, csv.Error, pickle.PickleError) as error:
            print("파일 저장 중 오류가 발생했습니다:", error)
            return False

    def load(self, file_name=None):
        """파일 확장자에 따라 건강정보를 불러온다."""
        if file_name is None:
            file_name = self.data_file

        if not os.path.exists(file_name):
            # 처음 실행하여 파일이 없는 경우 빈 목록으로 시작한다.
            self.records = []
            return False

        try:
            extension = os.path.splitext(file_name)[1].lower()

            if extension == ".json":
                with open(file_name, "r", encoding="utf-8") as file:
                    data = json.load(file)

                self.records = []
                for item in data:
                    record = HealthRecord(
                        item["id"], item["name"], item["birth_year"],
                        item["gender"], item["height"], item["weight"],
                        item.get("bmi", 0), item.get("status", "")
                    )
                    self.records.append(record)

            elif extension == ".csv":
                self.records = []
                with open(file_name, "r", encoding="utf-8-sig",
                          newline="") as file:
                    reader = csv.DictReader(file)
                    for item in reader:
                        record = HealthRecord(
                            item["id"], item["name"], item["birth_year"],
                            item["gender"], item["height"], item["weight"],
                            item.get("bmi", 0), item.get("status", "")
                        )
                        self.records.append(record)

            elif extension == ".txt":
                self.records = []
                with open(file_name, "r", encoding="utf-8") as file:
                    for line in file:
                        values = line.strip().split(",")
                        if len(values) == 8:
                            record = HealthRecord(
                                values[0], values[1], values[2],
                                values[3], values[4], values[5],
                                values[6], values[7]
                            )
                            self.records.append(record)

            elif extension == ".pkl":
                with open(file_name, "rb") as file:
                    loaded_records = pickle.load(file)

                self.records = loaded_records

            else:
                print("지원하지 않는 파일 형식입니다.")
                return False

            return True

        except (OSError, ValueError, KeyError, json.JSONDecodeError,
                csv.Error, pickle.PickleError, TypeError) as error:
            print("파일을 불러오는 중 오류가 발생했습니다:", error)
            self.records = []
            return False
