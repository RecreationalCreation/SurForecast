# ============================================================================
# 📚 Scripts de Administração do PostgreSQL
# ============================================================================
#
# Este diretório contém scripts utilitários para gerenciar o banco de dados
# PostgreSQL durante desenvolvimento e testes.
#
# Todos os scripts usam as configurações do `app/config.py` e variáveis
# de ambiente (.env) para se conectar ao banco de dados.

## 🔄 reset_postgres_db.py
# Reseta completamente o banco de dados:
# - ❌ Deleta todas as tabelas
# - ✅ Recria todas as tabelas
#
# Uso:
#   python scripts/reset_postgres_db.py
#
# Próximos passos após executar:
#   alembic upgrade head  # Aplicar migrations

## 🧹 clean_database.py
# Limpa dados mantendo o schema intacto:
# - Remove todos os registros das tabelas
# - Mantém a estrutura de tabelas
# - Mostra estatísticas do banco
#
# Uso:
#   python scripts/clean_database.py          # Limpar dados
#   python scripts/clean_database.py --stats  # Ver estatísticas

## 🛠️ clean_migration.py
# Gerencia o histórico de migrations:
# - Remove uma migration do alembic_version
# - Lista todas as migrations aplicadas
# - Útil para desfazer migrations com erro
#
# Uso:
#   python scripts/clean_migration.py --list                    # Listar
#   python scripts/clean_migration.py 9c2cb41c0581              # Remover
#
# Próximos passos após remover uma migration:
#   alembic downgrade -1  # Desfazer a última mudança no schema

# ============================================================================
# 🌍 Variáveis de Ambiente Esperadas
# ============================================================================
#
# DATABASE_URL
#   PostgreSQL connection string para desenvolvimento
#   Padrão: postgresql+asyncpg://surforecast:surforecast_dev@localhost:5432/surforecast_db
#
# TEST_DB_USER, TEST_DB_PASSWORD, TEST_DB_HOST, TEST_DB_PORT, TEST_DB_NAME
#   Variáveis específicas para testes (em conftest.py)
#   Padrão: surforecast_test_db no localhost
#
# DB_ECHO
#   Se true, ecoa todas as queries SQL para log
#   Padrão: false

# ============================================================================
# 💡 Workflow Recomendado
# ============================================================================
#
# 1️⃣ Desenvolvimento Local:
#    - Docker Compose está rodando (docker-compose up)
#    - Fazer mudanças no código
#    - Criar/atualizar migration: alembic revision --autogenerate -m "..."
#    - Aplicar: alembic upgrade head
#    - Testar mudanças
#    - Se precisar reverter: alembic downgrade -1
#
# 2️⃣ Testes:
#    - pytest roda com TEST_DB_* variáveis
#    - Cada teste usa novo schema (criado e deletado)
#    - Nenhuma limpeza manual necessária
#    - Para debug: adicionar --pdb ao pytest
#
# 3️⃣ Limpeza e Reset:
#    - Limpar dados: python scripts/clean_database.py
#    - Ver stats: python scripts/clean_database.py --stats
#    - Reset completo: python scripts/reset_postgres_db.py
#    - Listar migrations: python scripts/clean_migration.py --list
#
# 4️⃣ Em Produção:
#    - Use alembic upgrade head como parte do deploy
#    - Não use estes scripts em produção!
#    - Sempre fazer backup antes de migrations em prod

# ============================================================================
