FROM nginx:alpine

# Copiar archivos estáticos del frontend
COPY . /usr/share/nginx/html

# Configuración nginx para SPA y proxy al backend
COPY nginx.conf /etc/nginx/conf.d/default.conf

EXPOSE 80
