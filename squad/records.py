"""Таблица рекордов, хранящаяся в файле records.json."""
import json
import os
from datetime import datetime

from .constants import RECORDS_FILE

MAX_RECORDS = 10


class RecordTable:
    def __init__(self, path=RECORDS_FILE):
        self.path = path
        self.records = []          # список словарей {name, score, level, date}
        self.load()

    def load(self):
        if os.path.exists(self.path):
            try:
                with open(self.path, encoding="utf-8") as f:
                    self.records = json.load(f)
            except (OSError, json.JSONDecodeError):
                self.records = []

    def save(self):
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump(self.records, f, ensure_ascii=False, indent=2)

    def is_record(self, score):
        return score > 0 and (len(self.records) < MAX_RECORDS or score > self.records[-1]["score"])

    def add(self, name, score, level):
        """Добавить результат, отсортировать по убыванию очков, оставить 10 лучших.
        Возвращает место игрока (1..10) или None."""
        entry = {"name": name or "Боец", "score": score, "level": level,
                 "date": datetime.now().strftime("%d.%m.%Y")}
        self.records.append(entry)
        self.records.sort(key=lambda r: r["score"], reverse=True)
        self.records = self.records[:MAX_RECORDS]
        self.save()
        return self.records.index(entry) + 1 if entry in self.records else None
