# Isolated JavaScript/DOM/SQL runner. Build: docker build -t wm-runner .
FROM node:22-slim
ENV NODE_ENV=production RUNNER_HOST=0.0.0.0 RUNNER_PORT=8100
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci --omit=dev
COPY server.js worker.js ./
USER node
EXPOSE 8100
HEALTHCHECK --interval=30s --timeout=3s CMD node -e "fetch('http://127.0.0.1:8100/health').then(r=>process.exit(r.ok?0:1)).catch(()=>process.exit(1))"
CMD ["node", "server.js"]
