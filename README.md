# Автосалон на Django

Курсовая работа, вариант 19п - веб-приложение "Система управления автосалоном".

## Как запустить

Нужен Python 3.8–3.11 (проект сделан на Python 3.9 и Django 4.2.1).

```
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```

На Windows вместо `source venv/bin/activate` - `venv\Scripts\activate`.

Сайт открывается на http://127.0.0.1:8000/, админка - http://127.0.0.1:8000/admin/

`seed_demo` заполняет базу тестовыми данными (машины, заявки, сделки) и создаёт пользователей:

- admin / admin - администратор
- manager, manager2 / manager123 - менеджеры
- client, smirnova, kuznetsov, popova / client123 - покупатели

Если нужно заполнить базу заново: `python manage.py seed_demo --reset`

Тесты: `python manage.py test`
