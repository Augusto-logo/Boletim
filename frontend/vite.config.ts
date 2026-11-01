import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { loadEnv, type Plugin, type ViteDevServer } from 'vite'
import { defineConfig } from 'vitest/config'

const configUrl = (import.meta as ImportMeta & { url: string }).url
const sourceDirectory = new URL('./src', configUrl).pathname

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, '.', '')
  const isDevelopment = mode === 'development'
  const httpLogRelay: Plugin = {
    name: 'development-http-log-relay',
    configureServer(server: ViteDevServer) {
      server.middlewares.use(
        '/__dev/http-log',
        (incomingRequest: unknown, outgoingResponse: unknown) => {
          const request = incomingRequest as {
            method?: string
            setEncoding: (encoding: string) => void
            on: (event: string, callback: (data?: string) => void) => void
          }
          const response = outgoingResponse as {
            statusCode: number
            end: () => void
          }
          if (request.method !== 'POST') {
            response.statusCode = 405
            response.end()
            return
          }

          let body = ''
          request.setEncoding('utf8')
          request.on('data', (chunk) => {
            body += chunk ?? ''
          })
          request.on('end', () => {
            try {
              const entry: unknown = JSON.parse(body)
              server.config.logger.info(
                `[HTTP] ${JSON.stringify(entry, null, 2)}`,
              )
              response.statusCode = 204
            } catch {
              response.statusCode = 400
            }
            response.end()
          })
        },
      )
    },
  }
  return {
    plugins: [react(), tailwindcss(), ...(isDevelopment ? [httpLogRelay] : [])],
    resolve: {
      alias: {
        '@pages': `${sourceDirectory}/pages`,
        '@components': `${sourceDirectory}/components`,
        '@api': `${sourceDirectory}/api`,
        '@utils': `${sourceDirectory}/utils`,
        '@test': `${sourceDirectory}/test`,
        '@': sourceDirectory,
      },
    },
    server: {
      host: '0.0.0.0',
      port: 5173,
      strictPort: true,
      hmr: { clientPort: Number(env.NGINX_PORT ?? 8088) },
    },
    test: {
      environment: 'jsdom',
      setupFiles: ['./src/test/setup.ts'],
      css: true,
    },
  }
})
