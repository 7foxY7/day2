#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
if [ ! -x .venv/bin/python ]; then
  echo "Сначала создайте окружение по разделу «Запуск на Mac» в README.md."
  exit 1
fi
.venv/bin/python -m pytest -q
.venv/bin/python task2_tools/log_reader.py
.venv/bin/python task2_tools/decorators.py
.venv/bin/python task3_oop/reporting.py
.venv/bin/python task4_data/analyze_sales.py
echo "Практика выполнена. Результаты находятся в task3_oop и task4_data."
