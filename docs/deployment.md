# Implantação e operação inicial

> **Estado:** documento histórico para a topologia de produção inicialmente planejada com Django templates. Produção está fora do escopo atual e requer uma especificação nova para a arquitetura React/FastAPI/Django-core; não tratar os serviços abaixo como design de produção aprovado.

## Plataforma suportada inicialmente

- Host Windows de docente/administrador.
- Docker Desktop com backend WSL2 e integração habilitada para a distro usada.
- Containers Linux por Docker Compose.
- O ambiente Dev implementado oferece comandos GNU Make no WSL/Linux; no Windows, use WSL com integração Docker habilitada. A configuração de produção e os procedimentos específicos para PowerShell serão definidos quando o deploy Prod for implementado. Node não é dependência do host nem do frontend.
- Topologia deve continuar portátil para VM/Linux futuro, evitando dependências de caminho Windows no container.

## Containers

| Serviço | Responsabilidade | Porta no host? | Persistência |
|---|---|---:|---|
| `nginx` | Proxy/entrada de desenvolvimento LAN | Sim, LAN apenas | Configuração. |
| `web` | Django + Gunicorn (topologia antiga) | Não | Configuração; sem PDFs locais no filesystem efêmero. |
| `db` | PostgreSQL | Não | Volume do banco. |
| `whatsapp` | Adaptador FastAPI + Neonize | Não | Volume da sessão pareada. |

No desenvolvimento, `compose.dev.yaml` monta `./src` em `/app/src` e executa o Django `runserver`, que recarrega alterações de código e templates. Isso é exclusivo do ambiente Dev; produção usa Gunicorn e não deve montar o código-fonte do host.

Volume persistente adicional para PDFs e volume estático coletado. Separar dados persistentes de containers/imagens; reiniciar/remover containers não deve apagar volumes.

## Configuração

- `.env` local não versionado para configurações e segredo Django.
- Bootstrap administrativo lê username/senha inicial de configuração protegida e cria conta apenas se não houver administrador.
- Configurar domínio/IP interno, `ALLOWED_HOSTS`, CSRF trusted origins e URL HTTPS.
- Certificado TLS confiável nos dispositivos é fornecido pela escola/TI.
- Variáveis secretas não devem ser embutidas na imagem ou exibidas em terminal/logs.

## Inicialização conceitual

1. Instalar/abrir Docker Desktop e habilitar WSL2.
2. Obter o pacote/repositório e configurar o arquivo local de ambiente.
3. Construir imagens e iniciar Compose.
4. Executar migrações de forma controlada e bootstrap inicial se necessário.
5. Healthchecks confirmam PostgreSQL, Django, Nginx e adaptador WhatsApp.
6. Administrador acessa a URL LAN em HTTPS e realiza pareamento institucional.

Comandos exatos são parte de uma implementação futura, não presumidos nesta documentação.

## Nginx, TLS e rede

- Nginx é o único serviço acessível da LAN.
- TLS termina no Nginx; HTTP redireciona para HTTPS.
- A TI fornece DNS/nome interno e certificado confiável ou instala CA corporativa nos clientes.
- O firewall Windows permite a porta web apenas da rede/sub-rede autorizada.
- Sem port forwarding/exposição pública.
- Django, PostgreSQL e FastAPI/Neonize estão em rede Docker interna.
- Adaptador WhatsApp necessita saída à Internet para a conta pareada.

## Estáticos e uploads

- Build/entrypoint executa `collectstatic` de forma controlada; Nginx serve somente arquivos estáticos coletados.
- PDFs vivem em volume privado e nunca são servidos diretamente pelo Nginx.
- Upload é sincronizado e serializado. Nginx/Gunicorn devem ter body size e timeouts coerentes com o tamanho máximo futuro.

## Fora do MVP

- Backup e restauração automatizados, frequência e retenção.
- Processo Celery ou Redis.
- Instalador `.exe` ou provisionamento que instale Docker automaticamente.
- Monitoramento externo, atualização sem janela ou alta disponibilidade.
- Criptografia de aplicação; BitLocker no host pode ser habilitado pela instituição como medida operacional se disponível.
