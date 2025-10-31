-- ============================================================================
-- Migration 003: Add Chat Messages Table
-- ============================================================================
-- Description: Adicionar tabela para armazenar histórico de mensagens do chat
-- Date: 31 de outubro de 2025
-- ============================================================================

BEGIN;

CREATE TABLE IF NOT EXISTS chat_messages (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    message_text TEXT NOT NULL,
    response_text TEXT,
    beach_id INT REFERENCES beaches(id) ON DELETE SET NULL,
    used_location JSONB,
    used_date TEXT,
    orientation JSONB,
    best_windows JSONB,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_chat_messages_user ON chat_messages(user_id);
CREATE INDEX IF NOT EXISTS idx_chat_messages_beach ON chat_messages(beach_id);

COMMIT;
