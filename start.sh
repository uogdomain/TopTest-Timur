#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
if command -v uv >/dev/null 2>&1; then
    runner=uv
elif [ -x /tmp/toptest-tools/bin/uv ] && [ -O /tmp/toptest-tools ]; then
    runner=/tmp/toptest-tools/bin/uv
else
    python3 -m venv .venv
    .venv/bin/python -m pip install uv
    runner=.venv/bin/uv
fi
run_python() {
    "$runner" run --python 3.12 --with-requirements requirements-dev.txt python "$@"
}
case "${1:-serve}" in
    serve) exec "$runner" run --python 3.12 --with-requirements requirements.txt python main.py ;;
    db) exec "$runner" run --python 3.12 --with-requirements requirements.txt python show_posts.py ;;
    unit|qa)
        run_python -m coverage run --source=app -m unittest -v test_validation test_unit
        run_python -m coverage report --fail-under=80 -m app/auth.py app/posts.py app/validation.py
        if [ "$1" = qa ]; then
            run_python -m openapi_spec_validator openapi.yaml
            run_python -m coverage run --source=app,main -m unittest -v
            run_python -m coverage report -m --fail-under=80
            if [ -z "${CHROMIUM:-}" ]; then
                run_python -m playwright install chromium
            fi
            run_python check_swagger.py
            run_python check_frontend.py --screenshots .local/screenshots
        fi
        ;;
    allure)
        for tool in java npx; do
            command -v "$tool" >/dev/null || { echo "Для Allure требуется $tool" >&2; exit 1; }
        done
        if [ -z "${CHROMIUM:-}" ]; then
            run_python -m playwright install chromium
        fi
        results=.local/allure-results
        report=.local/allure-report
        mkdir -p "$results"
        # Даже при ошибке установки зависимостей прошлый прогон не попадёт в отчёт.
        rm -f -- "$results"/*-result.json
        status=0
        # Сохраняем отчёт и при падении теста. Код завершения pytest передаём вызывающему.
        "$runner" run --python 3.12 --with-requirements requirements-allure.txt \
            python -m pytest -q test_validation.py test_unit.py test_api.py qa_allure.py \
            --alluredir="$results" --clean-alluredir --allure-no-capture || status=$?
        compgen -G "$results/*-result.json" >/dev/null || { echo "Нет результатов Allure" >&2; exit 1; }
        npx --yes --package=allure-commandline@2.46.2 allure generate "$results" \
            --single-file --clean --lang ru --name "TopTest" -o "$report"
        echo "Allure: $report/index.html"
        exit "$status"
        ;;
    *) echo "bash start.sh [serve|db|unit|qa|allure]" >&2; exit 2 ;;
esac
