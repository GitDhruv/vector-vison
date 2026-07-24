# Build stage: compile the React TypeScript app
FROM node:20-alpine AS builder
WORKDIR /app

COPY package*.json ./
RUN npm ci

COPY . .
RUN npm run build

# Runtime stage: serve the compiled app with Nginx
FROM nginx:alpine

COPY --from=builder /app/build /usr/share/nginx/html

# Configure Nginx to listen on port 8080 (Cloud Run friendly)
ENV PORT=8080
RUN sed -i 's/listen       80;/listen 8080;/g' /etc/nginx/conf.d/default.conf \
 && sed -i 's/listen  \[::\]:80;/listen  [::]:8080;/g' /etc/nginx/conf.d/default.conf

EXPOSE 8080

CMD ["nginx", "-g", "daemon off;"]
