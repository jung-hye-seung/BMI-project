"""
health_gui.py - BMI 건강정보 관리 GUI

AI 사용 주석
- AI 종류: OpenAI ChatGPT (GPT-6)
- 사용 목적: 제출된 모듈 1(health_db.py), 모듈 2(health_logic.py)와
  모듈 3(Tkinter GUI)의 연동 코드 작성 및 예외 처리 보완
- 사용한 프롬프트: "모듈1과 모듈2 파일 및 프로젝트 PPT 요구사항을 참고하여
  health_db.py, health_logic.py, health_gui.py를 연결하는 GUI 코드를 작성해줘."
- 사용한 사람: 정혜승
- 사용 날짜: 2026-11-25
※ 실제 제출 전 본인이 코드를 이해하고 직접 실행·검증한 뒤 필요한 부분을 수정하세요.
"""

import csv
import os
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

from health_db import HealthRecord
from health_logic import HealthManager


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
DEFAULT_DATA_FILE = os.path.join(DATA_DIR, "health_data.json")


class HealthGUI:
    """건강정보 등록·조회·수정·삭제·통계를 제공하는 Tkinter 화면."""

    def __init__(self, root):
        self.root = root
        self.root.title("BMI 건강정보 관리 프로그램")
        self.root.geometry("1180x720")
        self.root.minsize(1000, 620)

        os.makedirs(DATA_DIR, exist_ok=True)
        # 모듈 2의 HealthManager가 모듈 1의 파일 관리자/레코드 클래스를 상속해 사용한다.
        self.manager = HealthManager(data_file=DEFAULT_DATA_FILE)
        self.selected_id = None

        self._make_style()
        self._make_widgets()
        self.refresh_table()

    def _make_style(self):
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure("Treeview", rowheight=27, font=("맑은 고딕", 9))
        style.configure("Treeview.Heading", font=("맑은 고딕", 9, "bold"))
        style.configure("TButton", font=("맑은 고딕", 9))
        style.configure("TLabelframe.Label", font=("맑은 고딕", 10, "bold"))

    def _make_widgets(self):
        title = ttk.Label(
            self.root, text="BMI 건강정보 관리 시스템",
            font=("맑은 고딕", 19, "bold")
        )
        title.pack(pady=(14, 8))

        form = ttk.LabelFrame(self.root, text="건강정보 입력 및 관리", padding=10)
        form.pack(fill="x", padx=14, pady=6)

        self.vars = {
            "id": tk.StringVar(),
            "name": tk.StringVar(),
            "birth_year": tk.StringVar(),
            "gender": tk.StringVar(value="남"),
            "height": tk.StringVar(),
            "weight": tk.StringVar(),
        }

        fields = [
            ("식별번호", "id"), ("이름", "name"),
            ("생년", "birth_year"), ("성별", "gender"),
            ("키(cm)", "height"), ("몸무게(kg)", "weight")
        ]
        for col, (label, key) in enumerate(fields):
            ttk.Label(form, text=label).grid(row=0, column=col, padx=5, pady=4)
            if key == "gender":
                widget = ttk.Combobox(
                    form, textvariable=self.vars[key],
                    values=("남", "여", "기타"), state="readonly", width=12
                )
            else:
                widget = ttk.Entry(form, textvariable=self.vars[key], width=17)
                if key == "id":
                    widget.configure(state="readonly")
            widget.grid(row=1, column=col, padx=5, pady=4, sticky="ew")

        buttons = ttk.Frame(form)
        buttons.grid(row=2, column=0, columnspan=6, sticky="w", pady=(9, 2))
        ttk.Button(buttons, text="신규 등록", command=self.add_record).pack(side="left", padx=3)
        ttk.Button(buttons, text="선택 정보 수정", command=self.update_record).pack(side="left", padx=3)
        ttk.Button(buttons, text="선택 정보 삭제", command=self.delete_record).pack(side="left", padx=3)
        ttk.Button(buttons, text="입력 초기화", command=self.clear_form).pack(side="left", padx=3)
        ttk.Button(buttons, text="통계 보기", command=self.show_statistics).pack(side="left", padx=3)

        search_frame = ttk.Frame(self.root)
        search_frame.pack(fill="x", padx=14, pady=(7, 3))
        ttk.Label(search_frame, text="이름 또는 식별번호 검색").pack(side="left", padx=(0, 7))
        self.search_var = tk.StringVar()
        search_entry = ttk.Entry(search_frame, textvariable=self.search_var, width=28)
        search_entry.pack(side="left")
        search_entry.bind("<Return>", lambda event: self.search_records())
        ttk.Button(search_frame, text="검색", command=self.search_records).pack(side="left", padx=4)
        ttk.Button(search_frame, text="전체 목록", command=self.refresh_table).pack(side="left", padx=4)

        file_frame = ttk.Frame(self.root)
        file_frame.pack(fill="x", padx=14, pady=3)
        ttk.Button(file_frame, text="CSV 파일 일괄 등록", command=self.import_csv).pack(side="left", padx=3)
        ttk.Label(file_frame, text="저장 형식").pack(side="left", padx=(18, 5))
        self.format_var = tk.StringVar(value="JSON")
        ttk.Combobox(
            file_frame, textvariable=self.format_var,
            values=("JSON", "CSV", "TXT", "Pickle"),
            state="readonly", width=10
        ).pack(side="left")
        ttk.Button(file_frame, text="다른 형식으로 저장", command=self.export_data).pack(side="left", padx=4)

        table_frame = ttk.Frame(self.root)
        table_frame.pack(fill="both", expand=True, padx=14, pady=8)

        columns = ("id", "name", "birth_year", "gender", "height", "weight", "bmi", "status")
        self.tree = ttk.Treeview(table_frame, columns=columns, show="headings", selectmode="browse")
        headings = {
            "id": "식별번호", "name": "이름", "birth_year": "생년",
            "gender": "성별", "height": "키(cm)", "weight": "몸무게(kg)",
            "bmi": "BMI", "status": "비만도"
        }
        widths = {"id": 145, "name": 100, "birth_year": 75, "gender": 65,
                  "height": 90, "weight": 100, "bmi": 80, "status": 90}
        for key in columns:
            self.tree.heading(key, text=headings[key])
            self.tree.column(key, width=widths[key], anchor="center")

        y_scroll = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        x_scroll = ttk.Scrollbar(table_frame, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=y_scroll.set, xscrollcommand=x_scroll.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        y_scroll.grid(row=0, column=1, sticky="ns")
        x_scroll.grid(row=1, column=0, sticky="ew")
        table_frame.rowconfigure(0, weight=1)
        table_frame.columnconfigure(0, weight=1)
        self.tree.bind("<<TreeviewSelect>>", self.on_row_select)

        self.status_var = tk.StringVar(value="준비")
        ttk.Label(self.root, textvariable=self.status_var, anchor="w").pack(fill="x", padx=16, pady=(0, 8))

    def _record_value(self, record, key):
        """HealthRecord 객체 또는 딕셔너리에서 값을 읽는다."""
        if isinstance(record, dict):
            return record.get(key, "")
        return getattr(record, key, "")

    def _read_form(self):
        """입력값을 검사하고 모듈에 전달할 딕셔너리로 반환한다."""
        name = self.vars["name"].get().strip()
        birth = self.vars["birth_year"].get().strip()
        gender = self.vars["gender"].get().strip()
        if not name:
            raise ValueError("이름을 입력하세요.")
        if not birth.isdigit() or len(birth) != 4:
            raise ValueError("생년은 4자리 숫자로 입력하세요.")
        if gender not in ("남", "여", "기타"):
            raise ValueError("성별을 선택하세요.")
        try:
            height = float(self.vars["height"].get())
            weight = float(self.vars["weight"].get())
        except ValueError:
            raise ValueError("키와 몸무게는 숫자로 입력하세요.")
        if height <= 0 or weight <= 0:
            raise ValueError("키와 몸무게는 0보다 커야 합니다.")
        if height > 300 or weight > 1000:
            raise ValueError("키 또는 몸무게 입력값을 확인하세요.")
        return {
            "name": name, "birth_year": int(birth), "gender": gender,
            "height": height, "weight": weight
        }

    def add_record(self):
        """신규 식별번호를 발급하고 모듈 2를 통해 등록한다."""
        try:
            data = self._read_form()
            record_id = self.manager.create_id()
            record = HealthRecord(
                record_id, data["name"], data["birth_year"], data["gender"],
                data["height"], data["weight"]
            )
            if not self.manager.add_record(record):
                messagebox.showwarning("중복 등록", "같은 식별번호 또는 동일한 개인 정보가 이미 등록되어 있습니다.")
                return
            self.refresh_table()
            self.clear_form()
            messagebox.showinfo("등록 완료", f"건강정보가 등록되었습니다.\n식별번호: {record_id}")
        except (ValueError, TypeError) as error:
            messagebox.showwarning("입력 확인", str(error))
        except Exception as error:
            messagebox.showerror("오류", f"등록 중 문제가 발생했습니다.\n{error}")

    def update_record(self):
        """선택한 레코드의 정보를 수정하고 BMI를 재계산한다."""
        if not self.selected_id:
            messagebox.showwarning("선택 필요", "수정할 행을 표에서 먼저 선택하세요.")
            return
        try:
            data = self._read_form()
            if not self.manager.update_record(self.selected_id, data):
                messagebox.showwarning("수정 실패", "해당 식별번호의 정보를 찾을 수 없습니다.")
                return
            self.refresh_table()
            messagebox.showinfo("수정 완료", "정보와 BMI가 수정되었습니다.")
        except (ValueError, TypeError) as error:
            messagebox.showwarning("입력 확인", str(error))
        except Exception as error:
            messagebox.showerror("오류", f"수정 중 문제가 발생했습니다.\n{error}")

    def delete_record(self):
        """선택한 레코드를 확인 후 삭제한다."""
        if not self.selected_id:
            messagebox.showwarning("선택 필요", "삭제할 행을 표에서 먼저 선택하세요.")
            return
        if not messagebox.askyesno("삭제 확인", f"{self.selected_id} 정보를 삭제하시겠습니까?"):
            return
        try:
            if self.manager.delete_record(self.selected_id):
                self.refresh_table()
                self.clear_form()
                messagebox.showinfo("삭제 완료", "선택한 건강정보를 삭제했습니다.")
            else:
                messagebox.showwarning("삭제 실패", "해당 정보를 찾을 수 없습니다.")
        except Exception as error:
            messagebox.showerror("오류", f"삭제 중 문제가 발생했습니다.\n{error}")

    def clear_form(self):
        """입력창을 비우고 신규 등록 상태로 되돌린다."""
        self.selected_id = None
        for key in self.vars:
            self.vars[key].set("남" if key == "gender" else "")
        self.tree.selection_remove(self.tree.selection())

    def refresh_table(self, records=None):
        """전달받은 레코드 또는 전체 레코드를 표에 표시한다."""
        if records is None:
            records = self.manager.get_records()
        for item in self.tree.get_children():
            self.tree.delete(item)
        for record in records:
            values = (
                self._record_value(record, "id"),
                self._record_value(record, "name"),
                self._record_value(record, "birth_year"),
                self._record_value(record, "gender"),
                f'{float(self._record_value(record, "height") or 0):.1f}',
                f'{float(self._record_value(record, "weight") or 0):.1f}',
                f'{float(self._record_value(record, "bmi") or 0):.2f}',
                self._record_value(record, "status")
            )
            self.tree.insert("", "end", iid=str(values[0]), values=values)
        self.status_var.set(f"등록된 건강정보: {len(self.manager.get_records())}명")

    def on_row_select(self, event=None):
        """표에서 행을 선택하면 입력 폼에 해당 데이터를 자동으로 채운다."""
        selected = self.tree.selection()
        if not selected:
            return
        record = self.manager.get_record(selected[0])
        if record is None:
            return
        self.selected_id = self._record_value(record, "id")
        for key in ("id", "name", "birth_year", "gender", "height", "weight"):
            self.vars[key].set(str(self._record_value(record, key)))

    def search_records(self):
        """이름 또는 식별번호로 검색한다."""
        keyword = self.search_var.get().strip()
        if not keyword:
            self.refresh_table()
            return
        results = self.manager.search_records(keyword)
        self.refresh_table(results)
        self.status_var.set(f"검색 결과: {len(results)}명")
        if not results:
            messagebox.showinfo("검색 결과", "일치하는 건강정보가 없습니다.")

    def show_statistics(self):
        """모듈 2에서 계산한 통계를 팝업으로 표시한다."""
        stats = self.manager.get_statistics()
        messagebox.showinfo(
            "건강정보 통계",
            f'전체 인원수: {stats["count"]}명\n'
            f'평균 키: {stats["average_height"]:.2f} cm\n'
            f'평균 몸무게: {stats["average_weight"]:.2f} kg\n'
            f'평균 BMI: {stats["average_bmi"]:.2f}\n\n'
            f'키 표준편차: {stats["height_std"]:.2f}\n'
            f'몸무게 표준편차: {stats["weight_std"]:.2f}\n'
            f'BMI 표준편차: {stats["bmi_std"]:.2f}'
        )

    def import_csv(self):
        """CSV 파일의 여러 레코드를 읽어 모듈 2의 중복 검사 후 등록한다."""
        path = filedialog.askopenfilename(
            title="CSV 파일 선택", filetypes=[("CSV 파일", "*.csv"), ("모든 파일", "*.*")]
        )
        if not path:
            return
        added, skipped = 0, 0
        try:
            with open(path, "r", encoding="utf-8-sig", newline="") as file:
                reader = csv.DictReader(file)
                required = {"name", "birth_year", "gender", "height", "weight"}
                if not reader.fieldnames or not required.issubset(set(reader.fieldnames)):
                    raise ValueError("CSV에는 name,birth_year,gender,height,weight 열이 필요합니다.")
                for row in reader:
                    try:
                        record_id = (row.get("id") or "").strip() or self.manager.create_id()
                        record = HealthRecord(
                            record_id, row["name"].strip(), int(row["birth_year"]),
                            row["gender"].strip(), float(row["height"]), float(row["weight"])
                        )
                        if self.manager.add_record(record):
                            added += 1
                        else:
                            skipped += 1
                    except (ValueError, TypeError, KeyError):
                        skipped += 1
            self.refresh_table()
            messagebox.showinfo("CSV 등록 결과", f"등록: {added}건\n중복 또는 오류로 제외: {skipped}건")
        except (OSError, csv.Error, ValueError) as error:
            messagebox.showerror("CSV 읽기 오류", str(error))

    def export_data(self):
        """선택한 파일 형식으로 현재 데이터를 별도 파일에 저장한다."""
        extensions = {"JSON": ".json", "CSV": ".csv", "TXT": ".txt", "Pickle": ".pkl"}
        selected_format = self.format_var.get()
        extension = extensions[selected_format]
        path = filedialog.asksaveasfilename(
            title="건강정보 저장",
            defaultextension=extension,
            initialfile="health_data" + extension,
            filetypes=[(selected_format + " 파일", "*" + extension)]
        )
        if not path:
            return
        try:
            success = self.manager.save(path)
            if success:
                messagebox.showinfo("저장 완료", f"파일을 저장했습니다.\n{path}")
            else:
                messagebox.showerror("저장 실패", "파일을 저장하지 못했습니다. 파일 형식을 확인하세요.")
        except Exception as error:
            messagebox.showerror("저장 오류", str(error))


def main():
    """프로그램을 실행한다."""
    root = tk.Tk()
    HealthGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
