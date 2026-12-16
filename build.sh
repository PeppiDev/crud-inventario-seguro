#!/usr/bin/env bash
# Build de Render. Si un paso falla, el despliegue se cancela y sigue la versión anterior.
set -o errexit -o nounset -o pipefail

python --version
python -m pip install -r requirements.txt
python manage.py check --deploy
python manage.py collectstatic --noinput
# En build porque el plan Free no incluye pre-deploy command.
python manage.py migrate --noinput
python manage.py bootstrap_cuentas
