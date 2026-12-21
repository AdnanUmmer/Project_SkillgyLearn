#!/usr/bin/env bash
# Pull the latest code and release it. Run as root on the VPS:
#   sudo bash /srv/skillgy/app/deploy/vps/deploy.sh
set -euo pipefail
BRANCH="${BRANCH:-claude/fervent-edison-589nt2}"
as_app() { sudo -H -u skillgy bash -c "set -a; . /etc/skillgy/skillgy.env; set +a; cd /srv/skillgy/app; $1"; }

as_app "git fetch --quiet origin $BRANCH && git checkout --quiet -B $BRANCH FETCH_HEAD"
as_app "/srv/skillgy/venv/bin/pip install --quiet --upgrade pip && /srv/skillgy/venv/bin/pip install --quiet -r requirements.txt"
as_app "/srv/skillgy/venv/bin/python manage.py collectstatic --no-input -v0"
as_app "/srv/skillgy/venv/bin/python manage.py migrate --no-input"
as_app "/srv/skillgy/venv/bin/python manage.py createcachetable"
as_app "/srv/skillgy/venv/bin/python manage.py seed_courses"   # only fills an empty database
as_app "/srv/skillgy/venv/bin/python manage.py check --deploy --fail-level ERROR"
systemctl restart skillgy
sleep 2
systemctl is-active --quiet skillgy && echo "Released $(sudo -H -u skillgy git -C /srv/skillgy/app rev-parse --short HEAD)."
