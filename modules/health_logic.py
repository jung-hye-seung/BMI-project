from statistics import mean, pstdev

from health_db import HealthManager as DBHealthManager


class HealthManager(DBHealthManager):
    """모듈 1의 데이터 관리자에 건강정보 관리 기능을 추가한다."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

    def _records(self):
        """모듈 1이 관리하는 건강정보 목록을 반환한다."""
        if hasattr(self, "records"):
            return self.records
        if hasattr(self, "health_records"):
            return self.health_records
        if hasattr(self, "health_list"):
            return self.health_list

        raise AttributeError(
            "health_db.py에서 건강정보 목록 변수 이름을 확인하세요."
        )

    def _get_value(self, record, key, default=None):
        """레코드가 딕셔너리 또는 객체인 경우 값을 가져온다."""
        if isinstance(record, dict):
            return record.get(key, default)
        return getattr(record, key, default)

    def _set_value(self, record, key, value):
        """레코드가 딕셔너리 또는 객체인 경우 값을 변경한다."""
        if isinstance(record, dict):
            record[key] = value
        else:
            setattr(record, key, value)

    def _find_by_id(self, record_id):
        """식별번호로 레코드를 찾아 반환한다. 없으면 None을 반환한다."""
        for record in self._records():
            if self._get_value(record, "id") == record_id:
                return record
        return None

    def _calculate_bmi(self, height, weight):
        """키(cm)와 몸무게(kg)로 BMI를 계산한다."""
        height_meter = height / 100
        bmi = weight / (height_meter ** 2)
        return round(bmi, 2)

    def _get_status(self, bmi):
        """BMI 값에 따라 비만도 상태를 반환한다."""
        if bmi < 18.5:
            return "저체중"
        elif bmi < 23:
            return "정상"
        elif bmi < 25:
            return "과체중"
        else:
            return "비만"

    def add_record(self, record):
        """건강정보를 추가한다. 중복이면 False, 성공이면 True를 반환한다."""
        records = self._records()

        record_id = self._get_value(record, "id")
        name = self._get_value(record, "name")

        if record_id and self._find_by_id(record_id) is not None:
            return False

        birth_year = self._get_value(record, "birth_year")
        gender = self._get_value(record, "gender")

        for old_record in records:
            if (
                self._get_value(old_record, "name") == name
                and self._get_value(old_record, "birth_year") == birth_year
                and self._get_value(old_record, "gender") == gender
            ):
                return False

        height = float(self._get_value(record, "height"))
        weight = float(self._get_value(record, "weight"))

        if height <= 0 or weight <= 0:
            raise ValueError("키와 몸무게는 0보다 커야 합니다.")

        bmi = self._calculate_bmi(height, weight)
        status = self._get_status(bmi)

        self._set_value(record, "bmi", bmi)
        self._set_value(record, "status", status)

        records.append(record)
        self.save()  
        return True

    def get_records(self):
        """전체 건강정보 목록을 반환한다."""
        return self._records()

    def get_record(self, record_id):
        """식별번호에 해당하는 건강정보를 반환한다."""
        return self._find_by_id(record_id)

    def search_records(self, keyword):
        """이름 또는 식별번호에 검색어가 포함된 레코드를 반환한다."""
        result = []
        keyword = str(keyword).strip().lower()

        for record in self._records():
            name = str(self._get_value(record, "name", "")).lower()
            record_id = str(self._get_value(record, "id", "")).lower()

            if keyword in name or keyword in record_id:
                result.append(record)

        return result

    def update_record(self, record_id, update_data):
        """
        식별번호로 건강정보를 수정한다.
        update_data는 수정할 항목을 담은 딕셔너리이다.
        예: {"height": 170, "weight": 65}
        """
        record = self._find_by_id(record_id)

        if record is None:
            return False

        allowed_fields = [
            "name", "birth_year", "gender",
            "height", "weight"
        ]

        for key in allowed_fields:
            if key in update_data:
                self._set_value(record, key, update_data[key])

        height = float(self._get_value(record, "height"))
        weight = float(self._get_value(record, "weight"))

        if height <= 0 or weight <= 0:
            raise ValueError("키와 몸무게는 0보다 커야 합니다.")

        bmi = self._calculate_bmi(height, weight)
        status = self._get_status(bmi)

        self._set_value(record, "bmi", bmi)
        self._set_value(record, "status", status)
        self.save() 

        return True

    def delete_record(self, record_id):
        """식별번호에 해당하는 건강정보를 삭제한다."""
        records = self._records()
        record = self._find_by_id(record_id)

        if record is None:
            return False

        records.remove(record)
        self.save()  
        return True

    def get_statistics(self):
        """
        전체 인원수와 키, 몸무게, BMI의 평균 및 표준편차를 반환한다.
        결과는 GUI나 콘솔에서 출력할 수 있도록 딕셔너리로 반환한다.
        """
        records = self._records()

        heights = []
        weights = []
        bmis = []

        for record in records:
            height = float(self._get_value(record, "height", 0))
            weight = float(self._get_value(record, "weight", 0))
            bmi = float(self._get_value(record, "bmi", 0))

            if height > 0:
                heights.append(height)
            if weight > 0:
                weights.append(weight)
            if bmi > 0:
                bmis.append(bmi)

        def get_average(values):
            if len(values) == 0:
                return 0
            return round(mean(values), 2)

        def get_standard_deviation(values):
            if len(values) == 0:
                return 0
            return round(pstdev(values), 2)

        return {
            "count": len(records),
            "average_height": get_average(heights),
            "average_weight": get_average(weights),
            "average_bmi": get_average(bmis),
            "height_std": get_standard_deviation(heights),
            "weight_std": get_standard_deviation(weights),
            "bmi_std": get_standard_deviation(bmis)
        }
