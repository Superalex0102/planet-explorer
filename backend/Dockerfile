FROM node:22.16.0-alpine3.22
WORKDIR /app
ENV NODE_ENV=production
COPY package.json package-lock.json ./
RUN npm ci --omit=dev && npm cache clean --force
COPY --chown=node:node server.js planets.json ./
USER node
EXPOSE 3000
CMD ["node", "server.js"]
