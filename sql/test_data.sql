/*
=============================================================================
ТЕСТОВЫЕ ДАННЫЕ ДЛЯ ПЛАТЁЖНОГО СЕРВИСА
=============================================================================
Этот скрипт наполняет базу данных тестовыми сценариями для проверки
работы триггеров и представлений. Все UUID фиксированы для удобства тестов.
*/

-- Очистка старых данных (на случай повторных запусков)
TRUNCATE TABLE payment_status_logs, ledger_entries, payments, orders CASCADE;

-- =============================================================================
-- СЦЕНАРИЙ 1: Успешный платёж через эквайринг (Полная оплата)
-- =============================================================================
-- Заказ на 100.00
INSERT INTO orders (id, total_amount) 
VALUES ('00000000-0000-0000-0000-000000000001', 100.00);

-- Намерение оплатить
INSERT INTO payments (id, order_id, method, external_metadata)
VALUES ('10000000-0000-0000-0000-000000000001', '00000000-0000-0000-0000-000000000001', 'acquiring', '{"bank_payment_id": "bank_trx_999"}'::jsonb);

-- История логов
INSERT INTO payment_status_logs (payment_id, status, change_source, raw_payload) VALUES 
('10000000-0000-0000-0000-000000000001', 'pending', 'internal', '{"message": "Payment initiated"}'::jsonb),
('10000000-0000-0000-0000-000000000001', 'hold', 'external', '{"message": "Funds locked by bank"}'::jsonb),
('10000000-0000-0000-0000-000000000001', 'completed', 'external', '{"message": "Success capture"}'::jsonb);

-- Факт движения денег (Леджер). Триггер в БД автоматически сделает статус заказа 'paid'
INSERT INTO ledger_entries (order_id, payment_id, entry_type, amount)
VALUES ('00000000-0000-0000-0000-000000000001', '10000000-0000-0000-0000-000000000001', 'deposit', 100.00);


-- =============================================================================
-- СЦЕНАРИЙ 2: Частичная оплата наличными
-- =============================================================================
-- Заказ на 200.00
INSERT INTO orders (id, total_amount) 
VALUES ('00000000-0000-0000-0000-000000000002', 200.00);

-- Намерение оплатить
INSERT INTO payments (id, order_id, method)
VALUES ('10000000-0000-0000-0000-000000000002', '00000000-0000-0000-0000-000000000002', 'cash');

-- Наличные обычно проходят мгновенно
INSERT INTO payment_status_logs (payment_id, status, change_source) VALUES 
('10000000-0000-0000-0000-000000000002', 'completed', 'manual');

-- Внесли только 50.00. Статус заказа станет 'partially_paid'
INSERT INTO ledger_entries (order_id, payment_id, entry_type, amount)
VALUES ('00000000-0000-0000-0000-000000000002', '10000000-0000-0000-0000-000000000002', 'deposit', 50.00);


-- =============================================================================
-- СЦЕНАРИЙ 3: Переплата (Overpaid)
-- =============================================================================
-- Заказ на 50.00
INSERT INTO orders (id, total_amount) 
VALUES ('00000000-0000-0000-0000-000000000003', 50.00);

INSERT INTO payments (id, order_id, method)
VALUES ('10000000-0000-0000-0000-000000000003', '00000000-0000-0000-0000-000000000003', 'cash');

INSERT INTO payment_status_logs (payment_id, status, change_source) VALUES 
('10000000-0000-0000-0000-000000000003', 'completed', 'manual');

-- По ошибке кассира внесли 60.00. Статус заказа станет 'overpaid'
INSERT INTO ledger_entries (order_id, payment_id, entry_type, amount)
VALUES ('00000000-0000-0000-0000-000000000003', '10000000-0000-0000-0000-000000000003', 'deposit', 60.00);


-- =============================================================================
-- СЦЕНАРИЙ 4: Полный возврат средств (Refund)
-- =============================================================================
-- Заказ на 150.00
INSERT INTO orders (id, total_amount) 
VALUES ('00000000-0000-0000-0000-000000000004', 150.00);

INSERT INTO payments (id, order_id, method, external_metadata)
VALUES ('10000000-0000-0000-0000-000000000004', '00000000-0000-0000-0000-000000000004', 'acquiring', '{"bank_payment_id": "bank_trx_777"}'::jsonb);

INSERT INTO payment_status_logs (payment_id, status, change_source) VALUES 
('10000000-0000-0000-0000-000000000004', 'pending', 'internal'),
('10000000-0000-0000-0000-000000000004', 'completed', 'external'),
('10000000-0000-0000-0000-000000000004', 'refunded', 'external');

-- Сначала был успешный платёж (статус стал 'paid')
INSERT INTO ledger_entries (order_id, payment_id, entry_type, amount)
VALUES ('00000000-0000-0000-0000-000000000004', '10000000-0000-0000-0000-000000000004', 'deposit', 150.00);

-- Затем провели операцию возврата с минусом. Сумма схлопнется в 0, статус вернётся в 'unpaid'
INSERT INTO ledger_entries (order_id, payment_id, entry_type, amount)
VALUES ('00000000-0000-0000-0000-000000000004', '10000000-0000-0000-0000-000000000004', 'refund', -150.00);


-- =============================================================================
-- СЦЕНАРИЙ 5: Неуспешная попытка оплаты (Факта движения денег нет)
-- =============================================================================
-- Заказ на 300.00
INSERT INTO orders (id, total_amount) 
VALUES ('00000000-0000-0000-0000-000000000005', 300.00);

INSERT INTO payments (id, order_id, method, external_metadata)
VALUES ('10000000-0000-0000-0000-000000000005', '00000000-0000-0000-0000-000000000005', 'acquiring', '{"bank_payment_id": "bank_trx_fail"}'::jsonb);

-- Логи показывают ошибку эквайринга
INSERT INTO payment_status_logs (payment_id, status, change_source, raw_payload) VALUES 
('10000000-0000-0000-0000-000000000005', 'pending', 'internal', '{}'::jsonb),
('10000000-0000-0000-0000-000000000005', 'failed', 'external', '{"error_code": "LIMIT_EXCEEDED", "description": "Insufficient funds"}'::jsonb);

-- В ledger_entries ничего не пишем. Заказ остаётся в статусе 'unpaid'.
