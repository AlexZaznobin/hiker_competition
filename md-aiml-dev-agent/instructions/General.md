1. Работай так:
вноси изменения в код/файлы
при необходимости делай локальные коммиты
push в remote не выполняй
PR не создавай и не обновляй


2. Сделай .venv в который установи  и две библиотеки:
--extra-index-url https://nexus.moedelo.org/repository/md-pypi-hosted/simple
--trusted-host nexus.moedelo.org
aiml-common
md-fastapi

3. Активируй окружение .venv и скопируй readme.md из from md.infrastructure.fastapi в корень проекта workspace с названием md-fastapi-readme.md

4. Создай структуру проекта,  описанную в md-fastapi-readme.md, если не знаешь как заполнять обязательные файлы оставь их пустыми и добавь todo. Не изобретай. 