# 📚 Índice de Documentação

## 🚀 Início Rápido

- **[README.md](../README.md)** - Visão geral do projeto
- **[docs/setup/README.md](./setup/README.md)** - Como configurar o ambiente

## 📖 Documentação Completa

### Backend

- **[docs/backend/README.md](./backend/README.md)** - Arquitetura e estrutura do backend
  - Endpoints principais
  - Estrutura de pastas
  - Fluxo de dados
  - Migrations
  - Testes

### Setup & Desenvolvimento

- **[docs/setup/README.md](./setup/README.md)** - Guia completo de setup
  - Início rápido (5 min)
  - Variáveis de ambiente
  - Desenvolvimento local
  - Docker
  - Banco de dados
  - Migrations
  - Testes
  - Troubleshooting

## 📜 Histórico & Reorganização

Documentos de referência sobre mudanças anteriores e reorganização do projeto:

- **[REORGANIZACAO_COMPLETA.md](./REORGANIZACAO_COMPLETA.md)** - Resumo da reorganização do projeto
- **[ANALISE_DOCUMENTOS_ANEXADOS.md](./ANALISE_DOCUMENTOS_ANEXADOS.md)** - Análise de cada arquivo durante limpeza
- **[GUIA_DOCUMENTOS_ANEXADOS.md](./GUIA_DOCUMENTOS_ANEXADOS.md)** - Guia detalhado do que fazer com cada doc
- **[ESTRUTURA_FINAL.md](./ESTRUTURA_FINAL.md)** - Sumário completo da estrutura final

### Histórico Técnico

- **[historical/POSTGRESQL_REFACTORING.md](./historical/POSTGRESQL_REFACTORING.md)** - Refatoração para PostgreSQL only
- **[historical/SUPABASE_MIGRATION_SUMMARY.md](./historical/SUPABASE_MIGRATION_SUMMARY.md)** - Análise de migração para Supabase
- **[historical/SUPABASE_SETUP_GUIDE.md](./historical/SUPABASE_SETUP_GUIDE.md)** - Guia de setup Supabase (análise)
- **[historical/SUPABASE_COMPARISON.md](./historical/SUPABASE_COMPARISON.md)** - Comparação de plataformas
- **[historical/MIGRATION_CHECKLIST.md](./historical/MIGRATION_CHECKLIST.md)** - Checklist de migração

## 🗂️ Organização

```
docs/
├── README.md (este arquivo - ÍNDICE)
│
├── 📋 REORGANIZACAO_COMPLETA.md       ← Leia isto para entender a limpeza
├── 📋 ANALISE_DOCUMENTOS_ANEXADOS.md  ← Análise de cada arquivo
├── 📋 GUIA_DOCUMENTOS_ANEXADOS.md     ← Guia detalhado
├── 📋 ESTRUTURA_FINAL.md              ← Sumário final
│
├── setup/                             # Setup e desenvolvimento
│   └── README.md
├── backend/                           # Documentação do backend
│   ├── README.md
│   └── QUICK_START.md
│
└── historical/                        # Histórico técnico
    ├── POSTGRESQL_REFACTORING.md
    ├── SUPABASE_MIGRATION_SUMMARY.md
    ├── SUPABASE_SETUP_GUIDE.md
    ├── SUPABASE_COMPARISON.md
    ├── MIGRATION_CHECKLIST.md
    ├── SUPABASE_MIGRATIONS.sql
    └── MIGRATIONS_SQL_REFERENCE.sql
```

## 🎯 Por Onde Começar?

### 👤 Novo no projeto?
1. Leia: [README.md](../README.md)
2. Siga: [docs/setup/README.md](./setup/README.md)
3. Explore: [docs/backend/README.md](./backend/README.md)

### 👨‍💻 Desenvolvedor experiente?
1. Clone o repo
2. Rode: `docker-compose up -d`
3. Veja: [docs/backend/README.md](./backend/README.md)

### 🤔 Precisa entender decisões anteriores?
Veja pasta [historical/](./historical/) para contexto sobre mudanças passadas.

## 🔗 Links Importantes

- **FastAPI Docs**: http://localhost:8000/docs
- **pgAdmin**: http://localhost:5050
- **Frontend**: http://localhost:5173

---

**Última atualização**: 30 de outubro de 2025
