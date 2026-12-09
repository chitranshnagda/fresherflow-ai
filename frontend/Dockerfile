FROM node:22-bookworm-slim AS build
WORKDIR /app
COPY . .
ARG NEXT_PUBLIC_SUPABASE_URL
ARG NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY
ENV BACKEND_URL=http://backend:8100 FRESHERFLOW_STANDALONE=1
RUN npm ci --no-audit --no-fund \
    && npm run build \
    && rm -rf node_modules /root/.npm .next/cache

FROM node:22-bookworm-slim
WORKDIR /app
ENV NODE_ENV=production HOSTNAME=0.0.0.0 PORT=3000
COPY --from=build --chown=node:node /app/.next/standalone ./
COPY --from=build --chown=node:node /app/.next/static ./.next/static
USER node
CMD ["node", "server.js"]
