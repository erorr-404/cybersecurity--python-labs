# Інструкція

## Варіант №3

- Предметна сфера: книжковий каталог.
- Одиниця спостереження: видання.
- X — кількість сторінок.
- Y — ціна, грн.
- Поріг T — 500 грн (Y >= 500).

## Встановлення

### 1. **Завантаження з репозиторію**

```bash
git clone 'https://github.com/erorr-404/cybersecurity--python-labs'
```

### 2. **Створення віртуального середовища `venv`**

- Для **Linux**:

```bash
cd ./cybersecurity--python-labs
python3 -m venv .venv
source .venv/bin/activate
```

- Для **Windows**:

```sh
cd ./cybersecurity--python-labs
python -m venv .venv
./venv/Scripts/activate
```

### 3. **Встановлення залежностей**

```bash
pip install -r requirements.txt
```

## Запуск

```bash
python3 -m labs.lab05.main --input-dir labs/lab05/data/variant_03 --output-dir labs/lab05/results/01
```

Для роботи, у папці `labs/lab05/data/variant_03` має бути 2 файла:

- `page_1.html`
- `page_2.html`

Папка `--output-dir` має бути пустою.

## Вихідні файли

- `clean.csv` - таблиця коректних записів, не містить дублікатів
- `group_summary.csv` - статистика по групам
- `rejected.csv` - таблиця некоректних записів
- `summary.json` - загальна статистика

## Автоматизовані тести

Запуск тестів:

```bash
python -m pytest labs/lab05/tests -v
```

## Перевірки Ruff

```bash
ruff check labs/lab05
ruff format --check labs/lab05
```

Тести знаходяться в директорії `labs/lab05/tests`.
