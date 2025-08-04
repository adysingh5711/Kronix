# Web process: gunicorn
web: env/bin/gunicorn --chdir $APP_HOME/src/backend/Kronix -c src/backend/Kronix/gunicorn.conf.py Kronix.wsgi -b 0.0.0.0:$PORT
# Worker process: qcluster
worker: env/bin/python src/backend/Kronix/manage.py qcluster
# Invoke commands
invoke: echo "" | echo "" && . env/bin/activate && invoke
# CLI: Provided for backwards compatibility
cli: echo "" | echo "" && . env/bin/activate && invoke
