#!/usr/bin/env bash
# One-time setup of Skillgy Learn on a Hostinger VPS (Ubuntu 24.04 or later).
# Safe on a server that already hosts other sites: it only adds its own user, database,
# nginx site and service. It never upgrades installed packages, removes other nginx
# sites, restarts nginx (it reloads it) or turns on a firewall.
# Run as root:  bash install.sh example.com https://github.com/OWNER/REPO.git
#   (an SSH URL like git@github.com:OWNER/REPO.git uses a read-only deploy key instead)
set -euo pipefail
DOMAIN="${1:?usage: install.sh DOMAIN GIT_URL}"
REPO="${2:?usage: install.sh DOMAIN GIT_URL}"
BRANCH="${BRANCH:-claude/fervent-edison-589nt2}"
[ "$(id -u)" = 0 ] || { echo "Run as root."; exit 1; }

echo "==> Packages (installs missing ones only, upgrades nothing)"
export DEBIAN_FRONTEND=noninteractive
apt-get update -q
apt-get install -y -q --no-upgrade python3-venv python3-dev build-essential git postgresql nginx \
    certbot python3-certbot-nginx openssl sudo

echo "==> App user and folders"
id skillgy >/dev/null 2>&1 || useradd --system --create-home --home-dir /srv/skillgy --shell /bin/bash skillgy
install -d -o skillgy -g skillgy -m 750 /srv/skillgy
install -d -o root -g skillgy -m 750 /etc/skillgy

echo "==> GitHub access"
case "$REPO" in https://*) ;; *)
if [ ! -f /srv/skillgy/.ssh/id_ed25519 ]; then
  sudo -H -u skillgy mkdir -p -m 700 /srv/skillgy/.ssh
  sudo -H -u skillgy ssh-keygen -q -t ed25519 -N "" -C "skillgy-vps" -f /srv/skillgy/.ssh/id_ed25519
fi
sudo -H -u skillgy bash -c 'ssh-keyscan -q github.com >> ~/.ssh/known_hosts 2>/dev/null; sort -u -o ~/.ssh/known_hosts ~/.ssh/known_hosts'
;; esac
if [ ! -d /srv/skillgy/app/.git ]; then
  if ! sudo -H -u skillgy git clone --quiet --branch "$BRANCH" "$REPO" /srv/skillgy/app; then
    echo
    echo "Could not clone the repository. Add this key on GitHub:"
    echo "  repo -> Settings -> Deploy keys -> Add deploy key (leave 'write access' off)"
    echo
    cat /srv/skillgy/.ssh/id_ed25519.pub
    echo
    echo "Then run this script again."
    exit 1
  fi
fi

echo "==> PostgreSQL"
if [ ! -f /etc/skillgy/skillgy.env ]; then
  DB_PASS="$(openssl rand -hex 24)"
  sudo -u postgres psql -q -v ON_ERROR_STOP=1 -v pass="$DB_PASS" <<'SQL'
SELECT 'CREATE ROLE skillgy LOGIN' WHERE NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'skillgy')\gexec
ALTER ROLE skillgy PASSWORD :'pass';
SELECT 'CREATE DATABASE skillgy OWNER skillgy' WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = 'skillgy')\gexec
SQL

  echo "==> Settings file /etc/skillgy/skillgy.env"
  umask 027
  cat > /etc/skillgy/skillgy.env <<ENV
DJANGO_DEBUG=false
DJANGO_SECRET_KEY=$(openssl rand -base64 48 | tr -d '\n=+/')
DATABASE_URL=postgres://skillgy:${DB_PASS}@127.0.0.1:5432/skillgy
DJANGO_ALLOWED_HOSTS=${DOMAIN},www.${DOMAIN}
DJANGO_CSRF_TRUSTED_ORIGINS=https://${DOMAIN},https://www.${DOMAIN}
DJANGO_HSTS_SECONDS=3600
CONTACT_EMAIL=

# Password-reset emails. Fill these in, then: systemctl restart skillgy
# (example for a Hostinger mailbox; check the SMTP details in hPanel -> Emails)
#EMAIL_HOST=smtp.hostinger.com
#EMAIL_PORT=587
#EMAIL_HOST_USER=no-reply@${DOMAIN}
#EMAIL_HOST_PASSWORD=
#DEFAULT_FROM_EMAIL=Skillgy Learn <no-reply@${DOMAIN}>
ENV
  chown root:skillgy /etc/skillgy/skillgy.env
  chmod 640 /etc/skillgy/skillgy.env
fi

echo "==> Python environment"
[ -d /srv/skillgy/venv ] || sudo -H -u skillgy python3 -m venv /srv/skillgy/venv

echo "==> Service and nginx site"
install -m 644 /srv/skillgy/app/deploy/vps/skillgy.service /etc/systemd/system/skillgy.service
install -m 755 /srv/skillgy/app/deploy/vps/skillgy-manage /usr/local/bin/skillgy-manage
sed "s/DOMAIN/${DOMAIN}/g" /srv/skillgy/app/deploy/vps/nginx.conf > /etc/nginx/sites-available/skillgy
[ -e /proc/net/if_inet6 ] || sed -i '/listen \[::\]/d' /etc/nginx/sites-available/skillgy   # server without IPv6
usermod -aG skillgy www-data          # nginx needs to reach the gunicorn socket
ln -sf /etc/nginx/sites-available/skillgy /etc/nginx/sites-enabled/skillgy
if ! nginx -t; then
  rm -f /etc/nginx/sites-enabled/skillgy   # leave the other sites exactly as they were
  echo "nginx config test failed; Skillgy site not enabled."; exit 1
fi
systemctl daemon-reload
systemctl enable --quiet skillgy
systemctl reload nginx                # reload, not restart: other sites stay up
# Firewall: only add rules if one is already on. Never switch it on here.
if command -v ufw >/dev/null && ufw status | grep -q "Status: active"; then
  ufw allow OpenSSH >/dev/null
  ufw allow 'Nginx Full' >/dev/null
fi

echo "==> First release"
BRANCH="$BRANCH" bash /srv/skillgy/app/deploy/vps/deploy.sh

cat <<DONE

Installed. Next:
  1. Point DNS for ${DOMAIN} (A record) at this server's IP, wait until it resolves.
  2. HTTPS:        certbot --nginx -d ${DOMAIN} -d www.${DOMAIN} --redirect -m YOU@EMAIL --agree-tos -n
  3. Admin login:  skillgy-manage createsuperuser
  4. Open https://${DOMAIN}/admin/
Later releases:   bash /srv/skillgy/app/deploy/vps/deploy.sh
DONE
