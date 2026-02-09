import sqlite3
import sys
from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout,
                             QHBoxLayout, QPushButton, QTableWidget, QTableWidgetItem,
                             QLabel, QLineEdit, QSpinBox, QComboBox, QMessageBox,
                             QTabWidget, QFormLayout, QGroupBox, QTextEdit)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont, QColor

DB_NAME = "students.db"


def connect_db():
    return sqlite3.connect(DB_NAME)


def create_tables():
    try:
        with connect_db() as conn:
            conn.executescript("""
            CREATE TABLE IF NOT EXISTS students (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL,
                group_name TEXT NOT NULL,
                year INTEGER NOT NULL
            );

            CREATE TABLE IF NOT EXISTS subjects (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT UNIQUE NOT NULL
            );

            CREATE TABLE IF NOT EXISTS teachers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS grades (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id INTEGER NOT NULL,
                subject_id INTEGER NOT NULL,
                teacher_id INTEGER NOT NULL,
                semester INTEGER NOT NULL,
                grade INTEGER CHECK(grade BETWEEN 1 AND 5),
                FOREIGN KEY(student_id) REFERENCES students(id),
                FOREIGN KEY(subject_id) REFERENCES subjects(id),
                FOREIGN KEY(teacher_id) REFERENCES teachers(id)
            );
            """)
            print("Таблицы успешно созданы или уже существуют")
    except Exception as e:
        print(f"Ошибка при создании таблиц: {e}")


class DatabaseManager:
    @staticmethod
    def get_students():
        with connect_db() as conn:
            return conn.execute("SELECT * FROM students").fetchall()

    @staticmethod
    def add_student(full_name, group_name, year):
        with connect_db() as conn:
            conn.execute(
                "INSERT INTO students (full_name, group_name, year) VALUES (?, ?, ?)",
                (full_name, group_name, year)
            )
            return True

    @staticmethod
    def get_subjects():
        with connect_db() as conn:
            return conn.execute("SELECT * FROM subjects").fetchall()

    @staticmethod
    def add_subject(name):
        with connect_db() as conn:
            conn.execute("INSERT OR IGNORE INTO subjects (name) VALUES (?)", (name,))
            return True

    @staticmethod
    def get_teachers():
        with connect_db() as conn:
            return conn.execute("SELECT * FROM teachers").fetchall()

    @staticmethod
    def add_teacher(full_name):
        with connect_db() as conn:
            conn.execute("INSERT INTO teachers (full_name) VALUES (?)", (full_name,))
            return True

    @staticmethod
    def add_grade(student_id, subject_id, teacher_id, semester, grade):
        with connect_db() as conn:
            conn.execute("""
            INSERT INTO grades (student_id, subject_id, teacher_id, semester, grade)
            VALUES (?, ?, ?, ?, ?)
            """, (student_id, subject_id, teacher_id, semester, grade))
            return True

    @staticmethod
    def get_student_grades(student_id):
        with connect_db() as conn:
            return conn.execute("""
            SELECT subjects.name,
                   teachers.full_name,
                   grades.semester,
                   grades.grade,
                   grades.id
            FROM grades
            JOIN subjects ON grades.subject_id = subjects.id
            JOIN teachers ON grades.teacher_id = teachers.id
            WHERE grades.student_id = ?
            ORDER BY semester
            """, (student_id,)).fetchall()

    @staticmethod
    def get_student_average(student_id):
        with connect_db() as conn:
            result = conn.execute("""
            SELECT ROUND(AVG(grade), 2)
            FROM grades
            WHERE student_id = ?
            """, (student_id,)).fetchone()
            return result[0] if result and result[0] else 0

    @staticmethod
    def get_all_grades():
        with connect_db() as conn:
            return conn.execute("""
            SELECT grades.id,
                   students.full_name,
                   subjects.name,
                   teachers.full_name,
                   grades.semester,
                   grades.grade
            FROM grades
            JOIN students ON grades.student_id = students.id
            JOIN subjects ON grades.subject_id = subjects.id
            JOIN teachers ON grades.teacher_id = teachers.id
            ORDER BY students.full_name, grades.semester
            """).fetchall()

    @staticmethod
    def delete_student(student_id):
        with connect_db() as conn:
            conn.execute("DELETE FROM grades WHERE student_id = ?", (student_id,))
            conn.execute("DELETE FROM students WHERE id = ?", (student_id,))
            return True

    @staticmethod
    def delete_grade(grade_id):
        with connect_db() as conn:
            conn.execute("DELETE FROM grades WHERE id = ?", (grade_id,))
            return True

    @staticmethod
    def get_student_name(student_id):
        with connect_db() as conn:
            result = conn.execute("SELECT full_name FROM students WHERE id = ?", (student_id,)).fetchone()
            return result[0] if result else "Неизвестный студент"


class StudentsTab(QWidget):
    def __init__(self):
        super().__init__()
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout()

        # Форма добавления студента
        group_box = QGroupBox("Добавить нового студента")
        form_layout = QFormLayout()

        self.name_input = QLineEdit()
        self.group_input = QLineEdit()
        self.year_input = QSpinBox()
        self.year_input.setRange(1, 6)
        self.year_input.setValue(1)

        form_layout.addRow("ФИО:", self.name_input)
        form_layout.addRow("Группа:", self.group_input)
        form_layout.addRow("Курс:", self.year_input)

        add_btn = QPushButton("Добавить студента")
        add_btn.clicked.connect(self.add_student)
        form_layout.addRow(add_btn)

        group_box.setLayout(form_layout)
        layout.addWidget(group_box)

        # Таблица студентов
        self.table = QTableWidget()
        self.table.setColumnCount(4)
        self.table.setHorizontalHeaderLabels(["ID", "ФИО", "Группа", "Курс"])
        layout.addWidget(QLabel("Список студентов:"))
        layout.addWidget(self.table)

        # Кнопка обновления
        refresh_btn = QPushButton("Обновить список")
        refresh_btn.clicked.connect(self.refresh_table)
        layout.addWidget(refresh_btn)

        # Кнопка удаления
        delete_btn = QPushButton("Удалить выбранного студента")
        delete_btn.clicked.connect(self.delete_student)
        delete_btn.setStyleSheet("background-color: #ff6b6b; color: white;")
        layout.addWidget(delete_btn)

        self.setLayout(layout)
        self.refresh_table()

    def add_student(self):
        name = self.name_input.text().strip()
        group = self.group_input.text().strip()
        year = self.year_input.value()

        if not name or not group:
            QMessageBox.warning(self, "Ошибка", "Заполните все поля!")
            return

        try:
            DatabaseManager.add_student(name, group, year)
            QMessageBox.information(self, "Успех", "Студент добавлен!")
            self.name_input.clear()
            self.group_input.clear()
            self.refresh_table()
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Ошибка при добавлении: {str(e)}")

    def refresh_table(self):
        try:
            students = DatabaseManager.get_students()
            self.table.setRowCount(len(students))

            for i, (id_, name, group, year) in enumerate(students):
                self.table.setItem(i, 0, QTableWidgetItem(str(id_)))
                self.table.setItem(i, 1, QTableWidgetItem(name))
                self.table.setItem(i, 2, QTableWidgetItem(group))
                self.table.setItem(i, 3, QTableWidgetItem(str(year)))

            self.table.resizeColumnsToContents()
        except sqlite3.OperationalError as e:
            QMessageBox.critical(self, "Ошибка базы данных", 
                               f"Ошибка при загрузке студентов: {str(e)}\n\n"
                               "Перезапустите приложение для создания таблиц.")
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Неизвестная ошибка: {str(e)}")

    def delete_student(self):
        selected = self.table.currentRow()
        if selected == -1:
            QMessageBox.warning(self, "Ошибка", "Выберите студента для удаления!")
            return

        student_id = int(self.table.item(selected, 0).text())
        student_name = self.table.item(selected, 1).text()

        reply = QMessageBox.question(
            self, "Подтверждение",
            f"Удалить студента {student_name}? Все его оценки также будут удалены.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )

        if reply == QMessageBox.StandardButton.Yes:
            DatabaseManager.delete_student(student_id)
            self.refresh_table()
            QMessageBox.information(self, "Успех", "Студент удален!")


class SubjectsTab(QWidget):
    def __init__(self):
        super().__init__()
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout()

        # Форма добавления предмета
        group_box = QGroupBox("Добавить новый предмет")
        form_layout = QFormLayout()

        self.subject_input = QLineEdit()
        form_layout.addRow("Название предмета:", self.subject_input)

        add_btn = QPushButton("Добавить предмет")
        add_btn.clicked.connect(self.add_subject)
        form_layout.addRow(add_btn)

        group_box.setLayout(form_layout)
        layout.addWidget(group_box)

        # Список предметов
        self.text_edit = QTextEdit()
        self.text_edit.setReadOnly(True)
        layout.addWidget(QLabel("Список предметов:"))
        layout.addWidget(self.text_edit)

        refresh_btn = QPushButton("Обновить список")
        refresh_btn.clicked.connect(self.refresh_list)
        layout.addWidget(refresh_btn)

        self.setLayout(layout)
        self.refresh_list()

    def add_subject(self):
        name = self.subject_input.text().strip()
        if not name:
            QMessageBox.warning(self, "Ошибка", "Введите название предмета!")
            return

        DatabaseManager.add_subject(name)
        QMessageBox.information(self, "Успех", "Предмет добавлен!")
        self.subject_input.clear()
        self.refresh_list()

    def refresh_list(self):
        try:
            subjects = DatabaseManager.get_subjects()
            text = ""
            for id_, name in subjects:
                text += f"{id_}. {name}\n"
            self.text_edit.setText(text)
        except sqlite3.OperationalError:
            self.text_edit.setText("Таблица предметов не создана. Перезапустите приложение.")


class TeachersTab(QWidget):
    def __init__(self):
        super().__init__()
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout()

        # Форма добавления преподавателя
        group_box = QGroupBox("Добавить нового преподавателя")
        form_layout = QFormLayout()

        self.teacher_input = QLineEdit()
        form_layout.addRow("ФИО преподавателя:", self.teacher_input)

        add_btn = QPushButton("Добавить преподавателя")
        add_btn.clicked.connect(self.add_teacher)
        form_layout.addRow(add_btn)

        group_box.setLayout(form_layout)
        layout.addWidget(group_box)

        # Список преподавателей
        self.text_edit = QTextEdit()
        self.text_edit.setReadOnly(True)
        layout.addWidget(QLabel("Список преподавателей:"))
        layout.addWidget(self.text_edit)

        refresh_btn = QPushButton("Обновить список")
        refresh_btn.clicked.connect(self.refresh_list)
        layout.addWidget(refresh_btn)

        self.setLayout(layout)
        self.refresh_list()

    def add_teacher(self):
        name = self.teacher_input.text().strip()
        if not name:
            QMessageBox.warning(self, "Ошибка", "Введите ФИО преподавателя!")
            return

        DatabaseManager.add_teacher(name)
        QMessageBox.information(self, "Успех", "Преподаватель добавлен!")
        self.teacher_input.clear()
        self.refresh_list()

    def refresh_list(self):
        try:
            teachers = DatabaseManager.get_teachers()
            text = ""
            for id_, name in teachers:
                text += f"{id_}. {name}\n"
            self.text_edit.setText(text)
        except sqlite3.OperationalError:
            self.text_edit.setText("Таблица преподавателей не создана. Перезапустите приложение.")


class GradesTab(QWidget):
    def __init__(self):
        super().__init__()
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout()

        # Форма добавления оценки
        group_box = QGroupBox("Поставить оценку")
        form_layout = QFormLayout()

        self.student_combo = QComboBox()
        self.subject_combo = QComboBox()
        self.teacher_combo = QComboBox()
        self.semester_spin = QSpinBox()
        self.semester_spin.setRange(1, 12)
        self.semester_spin.setValue(1)
        self.grade_spin = QSpinBox()
        self.grade_spin.setRange(1, 5)
        self.grade_spin.setValue(3)

        form_layout.addRow("Студент:", self.student_combo)
        form_layout.addRow("Предмет:", self.subject_combo)
        form_layout.addRow("Преподаватель:", self.teacher_combo)
        form_layout.addRow("Семестр:", self.semester_spin)
        form_layout.addRow("Оценка (1-5):", self.grade_spin)

        add_btn = QPushButton("Поставить оценку")
        add_btn.clicked.connect(self.add_grade)
        form_layout.addRow(add_btn)

        group_box.setLayout(form_layout)
        layout.addWidget(group_box)

        # Таблица всех оценок
        self.table = QTableWidget()
        self.table.setColumnCount(6)  # Добавили столбец для ID
        self.table.setHorizontalHeaderLabels(["ID", "Студент", "Предмет", "Преподаватель", "Семестр", "Оценка"])
        self.table.setColumnHidden(0, True)  # Скрываем ID для пользователя
        layout.addWidget(QLabel("Все оценки:"))
        layout.addWidget(self.table)

        # Обновить комбо-боксы
        refresh_btn = QPushButton("Обновить данные")
        refresh_btn.clicked.connect(self.refresh_all)
        layout.addWidget(refresh_btn)

        # Кнопка удаления оценки
        delete_btn = QPushButton("Удалить выбранную оценку")
        delete_btn.clicked.connect(self.delete_grade)
        delete_btn.setStyleSheet("background-color: #ff6b6b; color: white;")
        layout.addWidget(delete_btn)

        self.setLayout(layout)
        self.refresh_all()

    def refresh_all(self):
        self.refresh_combos()
        self.refresh_table()

    def refresh_combos(self):
        self.student_combo.clear()
        self.subject_combo.clear()
        self.teacher_combo.clear()

        try:
            students = DatabaseManager.get_students()
            for id_, name, group, year in students:
                self.student_combo.addItem(f"{name} ({group})", id_)
        except sqlite3.OperationalError:
            pass

        try:
            subjects = DatabaseManager.get_subjects()
            for id_, name in subjects:
                self.subject_combo.addItem(name, id_)
        except sqlite3.OperationalError:
            pass

        try:
            teachers = DatabaseManager.get_teachers()
            for id_, name in teachers:
                self.teacher_combo.addItem(name, id_)
        except sqlite3.OperationalError:
            pass

    def refresh_table(self):
        try:
            grades = DatabaseManager.get_all_grades()
            self.table.setRowCount(len(grades))

            for i, (grade_id, student, subject, teacher, semester, grade) in enumerate(grades):
                # ID (скрытый столбец)
                self.table.setItem(i, 0, QTableWidgetItem(str(grade_id)))
                # Студент
                self.table.setItem(i, 1, QTableWidgetItem(student))
                # Предмет
                self.table.setItem(i, 2, QTableWidgetItem(subject))
                # Преподаватель
                self.table.setItem(i, 3, QTableWidgetItem(teacher))
                # Семестр
                self.table.setItem(i, 4, QTableWidgetItem(str(semester)))
                # Оценка с цветом
                grade_item = QTableWidgetItem(str(grade))
                if grade == 5:
                    grade_item.setBackground(QColor(144, 238, 144))  # Светло-зеленый
                elif grade == 4:
                    grade_item.setBackground(QColor(255, 255, 153))  # Светло-желтый
                elif grade == 3:
                    grade_item.setBackground(QColor(173, 216, 230))  # Светло-синий
                else:
                    grade_item.setBackground(QColor(255, 182, 193))  # Светло-красный
                self.table.setItem(i, 5, grade_item)

            self.table.resizeColumnsToContents()
        except sqlite3.OperationalError:
            self.table.setRowCount(0)

    def add_grade(self):
        student_id = self.student_combo.currentData()
        subject_id = self.subject_combo.currentData()
        teacher_id = self.teacher_combo.currentData()
        semester = self.semester_spin.value()
        grade = self.grade_spin.value()

        if not all([student_id, subject_id, teacher_id]):
            QMessageBox.warning(self, "Ошибка", "Заполните все поля!")
            return

        try:
            DatabaseManager.add_grade(student_id, subject_id, teacher_id, semester, grade)
            QMessageBox.information(self, "Успех", "Оценка добавлена!")
            self.refresh_table()
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Ошибка при добавлении оценки: {str(e)}")

    def delete_grade(self):
        selected = self.table.currentRow()
        if selected == -1:
            QMessageBox.warning(self, "Ошибка", "Выберите оценку для удаления!")
            return

        # Получаем ID оценки из скрытого столбца
        grade_id = int(self.table.item(selected, 0).text())
        
        # Получаем информацию об оценке для сообщения
        student_name = self.table.item(selected, 1).text()
        subject = self.table.item(selected, 2).text()
        grade_value = self.table.item(selected, 5).text()

        reply = QMessageBox.question(
            self, "Подтверждение",
            f"Удалить оценку {grade_value} по предмету '{subject}' для студента {student_name}?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )

        if reply == QMessageBox.StandardButton.Yes:
            try:
                DatabaseManager.delete_grade(grade_id)
                QMessageBox.information(self, "Успех", "Оценка удалена!")
                self.refresh_table()
            except Exception as e:
                QMessageBox.critical(self, "Ошибка", f"Ошибка при удалении: {str(e)}")


class StatsTab(QWidget):
    def __init__(self):
        super().__init__()
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout()

        # Выбор студента для статистики
        group_box = QGroupBox("Статистика студента")
        form_layout = QFormLayout()

        self.student_combo = QComboBox()
        form_layout.addRow("Студент:", self.student_combo)

        stats_btn = QPushButton("Показать статистику")
        stats_btn.clicked.connect(self.show_stats)
        form_layout.addRow(stats_btn)

        group_box.setLayout(form_layout)
        layout.addWidget(group_box)

        # Область для вывода статистики
        self.stats_text = QTextEdit()
        self.stats_text.setReadOnly(True)
        layout.addWidget(self.stats_text)

        # Кнопка обновления списка
        refresh_btn = QPushButton("Обновить список студентов")
        refresh_btn.clicked.connect(self.refresh_students)
        layout.addWidget(refresh_btn)

        self.setLayout(layout)
        self.refresh_students()

    def refresh_students(self):
        self.student_combo.clear()
        try:
            students = DatabaseManager.get_students()
            for id_, name, group, year in students:
                self.student_combo.addItem(f"{name} ({group}, {year} курс)", id_)
        except sqlite3.OperationalError:
            pass

    def show_stats(self):
        student_id = self.student_combo.currentData()
        if not student_id:
            QMessageBox.warning(self, "Ошибка", "Выберите студента!")
            return

        try:
            grades = DatabaseManager.get_student_grades(student_id)
            avg = DatabaseManager.get_student_average(student_id)

            student_name = DatabaseManager.get_student_name(student_id)
            
            text = f"📊 Статистика студента: {student_name}\n"
            text += "=" * 50 + "\n"
            
            if not grades:
                text += "Нет оценок\n"
            else:
                for subject, teacher, semester, grade, grade_id in grades:
                    # Цвет для оценки
                    if grade == 5:
                        grade_text = f"✅ {grade}"
                    elif grade == 4:
                        grade_text = f"👍 {grade}"
                    elif grade == 3:
                        grade_text = f"👌 {grade}"
                    else:
                        grade_text = f"⚠️ {grade}"
                        
                    text += f"• {subject}\n"
                    text += f"  Преподаватель: {teacher}\n"
                    text += f"  Семестр: {semester}, Оценка: {grade_text}\n"
                    text += "-" * 50 + "\n"
            
            text += f"\n📈 Средний балл: {avg:.2f}"
            
            self.stats_text.setText(text)
        except sqlite3.OperationalError:
            self.stats_text.setText("Ошибка базы данных. Таблицы не созданы.")


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        # Создаем таблицы в БД перед инициализацией UI
        create_tables()
        self.init_ui()

    def init_ui(self):
        self.setWindowTitle("Система управления студентами")
        self.setGeometry(100, 100, 1000, 700)

        # Создаем вкладки
        tab_widget = QTabWidget()

        tab_widget.addTab(StudentsTab(), "🎓 Студенты")
        tab_widget.addTab(SubjectsTab(), "📚 Предметы")
        tab_widget.addTab(TeachersTab(), "👨‍🏫 Преподаватели")
        tab_widget.addTab(GradesTab(), "📝 Оценки")
        tab_widget.addTab(StatsTab(), "📊 Статистика")

        self.setCentralWidget(tab_widget)

        # Статус бар
        self.statusBar().showMessage("Готово")


def main():
    app = QApplication(sys.argv)
    
    # Устанавливаем стиль
    app.setStyle("Fusion")
    
    window = MainWindow()
    window.show()
    
    sys.exit(app.exec())


if __name__ == "__main__":
    # Убедитесь, что файл НЕ называется sqlite3.py или другими именами стандартных библиотек
    if __file__.endswith('sqlite3.py'):
        print("ОШИБКА: Файл не должен называться sqlite3.py!")
        print("Переименуйте файл, например, в student_management_system.py")
        sys.exit(1)
    
    main()