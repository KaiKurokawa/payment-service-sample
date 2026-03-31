/*
=============================================================================
АРХИТЕКТУРА ФИНАНСОВОГО ЯДРА: ПЛАТЁЖНЫЙ СЕРВИС (IMMUTABLE LEDGER DESIGN)
=============================================================================

ДАННАЯ СХЕМА РЕАЛИЗУЕТ ОТКАЗОУСТОЙЧИВУЮ СИСТЕМУ УЧЁТА ДЕНЕЖНЫХ СРЕДСТВ, 
ПОСТРОЕННУЮ НА ПРИНЦИПАХ НЕИЗМЕНЯЕМОГО ЖУРНАЛА (LEDGER).

--- КЛЮЧЕВЫЕ КОНЦЕПЦИИ ДИЗАЙНА ---

1. РАЗДЕЛЕНИЕ НАМЕРЕНИЙ И ФАКТОВ:
   - Журнал статусов (payment_status_logs) фиксирует «путь» платежа: все попытки, 
     ошибки эквайринга, ожидания и холды. Это наш инструмент для дебага и аналитики.
   - Финансовый журнал (ledger_entries) фиксирует только успешные движения денег.
     Если записи нет в леджере — значит, с точки зрения системы, денег нет.

2. ПРИНЦИП ЕДИНСТВЕННОГО ИСТОЧНИКА ИСТИНЫ (SSOT):
   - Все балансы, остатки и финальные статусы заказов рассчитываются только 
     на основе агрегации записей из ledger_entries. 

3. БАЛАНС МЕЖДУ СКОРОСТЬЮ И ТОЧНОСТЬЮ:
   - Для аналитики и сложных отчетов используется VIEW (order_balances), которая 
     гарантирует математическую точность "на лету".
   - Для быстродействия API используется денормализованное поле (orders.current_status), 
     которое синхронизируется триггером. Это позволяет мгновенно фильтровать заказы, 
     не теряя в консистентности.

4. ЗАЩИТА ОТ ЧЕЛОВЕЧЕСКОГО ФАКТОРА:
   - Финансовый журнал защищен триггером на уровне ядра БД: операции UPDATE и DELETE 
     запрещены. Ошибки исправляются только корректирующими записями (сторнирование), 
     что сохраняет полный аудиторский след для регуляторов.

--- ТЕХНИЧЕСКИЕ ОСОБЕННОСТИ ---
- UUID (v4) для первичных ключей сущностей (безопасность и распределенность).
- Identity Columns (BigInt) для логов (производительность и порядок).
- Numeric(14,2) для всех денежных операций (защита от ошибок плавающей точки).
- JSONB для метаданных (гибкость интеграции с любыми банковскими API).

АВТОР: Kai Kurokawa
ДАТА: 2026-03-27
=============================================================================
*/

-- region Типы

-- Расширение для генерации UUID на стороне базы данных, функцией gen_random_uuid.
CREATE EXTENSION IF NOT EXISTS pgcrypto;

-- Способы оплаты.
CREATE TYPE payment_method_type AS ENUM (
    'cash',      -- наличные
    'acquiring'  -- эквайринг
);

-- Статусы платежа.
CREATE TYPE payment_status_type AS ENUM (
    'pending',    -- ожидает оплаты
    'hold',       -- средства захолдированы
    'completed',  -- успешно завершён
    'failed',     -- неуспешный
    'refunded'    -- возвращён
);

-- Статус заказа.
CREATE TYPE order_status_type AS ENUM (
    'unpaid',         -- не оплачен
    'partially_paid', -- частично оплачен
    'paid',           -- полностью оплачен
    'overpaid'        -- переплата (защитный статус)
);

-- Типы записей в финансовом журнале (ledger).
CREATE TYPE ledger_entry_type AS ENUM (
    'deposit',    -- поступление
    'refund',     -- возврат
    'correction'  -- корректировка
);

-- Источник изменения статуса.
CREATE TYPE status_change_source_type AS ENUM (
    'manual',     -- администратор или оператор (ручное вмешательство)
    'external',   -- внешняя платёжная система (банк или эквайринг)
    'internal'    -- внутренние компоненты системы (кассовое оборудование, обработчики наличных платежей и т.д.)
);

-- Абсолютные суммы (цены, лимиты, суммы заказов).
CREATE DOMAIN amount_positive_domain AS NUMERIC(14,2) -- обязательство
    NOT NULL
    CHECK (VALUE >= 0)
    CHECK (VALUE = ROUND(VALUE, 2));

-- Денежные движения (дельты).
CREATE DOMAIN amount_delta_domain AS NUMERIC(14,2) -- событие
    NOT NULL
    CHECK (VALUE <> 0)
    CHECK (VALUE = ROUND(VALUE, 2));

-- Агрегированные балансы (результат сложения дельт).
CREATE DOMAIN amount_balance_domain AS NUMERIC(14,2) -- агрегат
    NOT NULL
    CHECK (VALUE = ROUND(VALUE, 2));

-- endregion

-- region Таблицы

-- region Бизнес-сущности

-- region Заказы

CREATE TABLE orders (
    id                 UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    total_amount       amount_positive_domain NOT NULL,

    -- Поле для быстрого чтения текущего состояния заказа.
    -- Обновляется триггером после любых изменений в журнале операций.
    current_status     order_status_type NOT NULL DEFAULT 'unpaid',

    created_at         TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at         TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

COMMENT ON TABLE orders IS 
'Заказы клиентов — основная бизнес-сущность системы, представляющая соглашения на приобретение товаров или услуг и служащая основанием для платежей.';

COMMENT ON COLUMN orders.total_amount IS 'Общая сумма заказа, подлежащая покрытию платежами.';

COMMENT ON COLUMN orders.current_status IS 
'Денормализованное текущее состояние заказа для повышения производительности.
Источником истины является журнал операций.';

-- endregion

-- region Платежи

CREATE TABLE payments (
    id                 UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    order_id           UUID NOT NULL REFERENCES orders(id) ON DELETE RESTRICT,
    method             payment_method_type NOT NULL,
    external_metadata  JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at         TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

COMMENT ON TABLE payments IS 
'Фиксирует намерение совершить платёж и связывает заказ с внешними платёжными системами. 
Одна запись соответствует одному платёжному намерению и одному взаимодействию с внешней платёжной системой.';

COMMENT ON COLUMN payments.external_metadata IS 
'Паспорт платежа во внешней платёжной системе.
Содержит стабильные идентификаторы транзакции и параметры отправленные при инициации платежа.
Используется для связи с внешней системой, выполнения повторных запросов, сверок и возвратов. 
Одна запись на один платёж.';

-- endregion

-- endregion

-- region Журналы изменений

-- region Финансовый журнал

-- Абсолютный источник истины по всем финансовым движениям. Таблица предназначена только для INSERT.
CREATE TABLE ledger_entries (
    id                 BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    order_id           UUID NOT NULL REFERENCES orders(id) ON DELETE RESTRICT,
    payment_id         UUID NOT NULL REFERENCES payments(id) ON DELETE RESTRICT,
    entry_type         ledger_entry_type NOT NULL,

    -- Положительное значение — поступление денег, отрицательное — списание (возвраты).
    amount             amount_delta_domain,

    recorded_at        TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

COMMENT ON TABLE ledger_entries IS
'Неизменяемый финансовый журнал (immutable ledger).
Абсолютный источник истины для расчёта всех балансов и состояний заказов.';

COMMENT ON COLUMN ledger_entries.entry_type IS
'Бизнес-причина финансовой операции. Направление движения средств определяется знаком суммы.';

COMMENT ON COLUMN ledger_entries.amount IS
'Сумма операции. Положительное значение — поступление, отрицательное — списание (возврат или корректировка).';

-- endregion

-- region Журнал статусов платежей

-- Хронологическая история всех изменений статусов платежей.
CREATE TABLE payment_status_logs (
    id                 BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    payment_id         UUID NOT NULL REFERENCES payments(id) ON DELETE RESTRICT,
    status             payment_status_type NOT NULL,
    change_source      status_change_source_type NOT NULL,

    -- Сырой ответ от провайдера или сообщение об ошибке для отладки.
    raw_payload        JSONB,

    recorded_at        TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

COMMENT ON TABLE payment_status_logs IS
'Аудиторская история изменений статусов платежей.
Фиксирует каждое изменение статуса с указанием источника и полными данными от эквайринга.';

COMMENT ON COLUMN payment_status_logs.change_source IS
'Источник изменения статуса платежа: внешний шлюз (банк), внутренние компоненты системы или ручное вмешательство администратора.';

-- endregion

-- endregion

-- endregion

-- region Индексы

-- Быстрый поиск записей журнала для расчёта баланса по заказу.
CREATE INDEX index_ledger_order_id 
    ON ledger_entries(order_id);

-- Быстрый поиск и сортировка истории изменений статуса платежа.
CREATE INDEX index_status_logs_payment_id 
    ON payment_status_logs(payment_id, recorded_at DESC);

-- Функциональный индекс для поиска платежа по bank_payment_id внутри external_metadata.
-- Ключ: 'bank_payment_id' -- это идентификатор из внешней системы. При смене ключа индекс необходимо пересоздать.
CREATE INDEX index_bank_payment_id 
    ON payments ((external_metadata->>'bank_payment_id'))
    WHERE (external_metadata ? 'bank_payment_id');

-- Индекс по внешнему ключу для JOIN'ов с таблицей orders.
CREATE INDEX index_payments_order_id 
    ON payments(order_id);

-- Индекс по внешнему ключу для JOIN'ов с таблицей payments.
CREATE INDEX index_ledger_payment_id 
    ON ledger_entries(payment_id);

-- endregion

-- region Представления

-- region Актуальные балансы заказов

-- Консолидированная финансовая витрина, рассчитываемая динамически на основе журнала операций.
-- Гарантирует единообразие расчётов для API, интерфейса и аналитики.
CREATE OR REPLACE VIEW order_balances AS
WITH 
    -- Предварительная агрегация журнала для изоляции расчётов и повышения производительности.
    ledger_aggregation AS (
        SELECT
            ledger_entries.order_id,
            COALESCE(SUM(ledger_entries.amount), 0) AS total_paid_sum
        FROM ledger_entries
        GROUP BY ledger_entries.order_id
    )

SELECT
    -- Идентификаторы.
    orders.id AS order_id,
    orders.total_amount AS target_amount,

    -- Финансовые агрегаты из неизменяемого журнала.
    COALESCE(ledger_aggregation.total_paid_sum, 0) AS total_paid,

    -- Остаток к оплате (не может быть отрицательным благодаря GREATEST).
    GREATEST(
        orders.total_amount - COALESCE(ledger_aggregation.total_paid_sum, 0), 
        0::numeric
    ) AS remaining_amount,

    -- Расчётный статус (строго на основе движения денежных средств).
    CASE
        WHEN COALESCE(ledger_aggregation.total_paid_sum, 0) <= 0 
            THEN 'unpaid'::order_status_type
        WHEN COALESCE(ledger_aggregation.total_paid_sum, 0) < orders.total_amount
            THEN 'partially_paid'::order_status_type
        WHEN COALESCE(ledger_aggregation.total_paid_sum, 0) = orders.total_amount
            THEN 'paid'::order_status_type
        ELSE 'overpaid'::order_status_type -- сигнал о превышении суммы оплаты
    END AS calculated_status,

    -- Метаданные для аудита.
    (COALESCE(ledger_aggregation.total_paid_sum, 0) >= orders.total_amount) AS is_fully_settled,
    CURRENT_TIMESTAMP AS view_generated_at

FROM orders
LEFT JOIN ledger_aggregation 
       ON orders.id = ledger_aggregation.order_id;

COMMENT ON VIEW order_balances IS 
'Центральная финансовая витрина. Обеспечивает единую логику расчёта баланса и статуса заказа во всей системе.';

COMMENT ON COLUMN order_balances.total_paid IS 
'Чистая сумма всех успешных записей в журнале (поступления минус возвраты).';

COMMENT ON COLUMN order_balances.remaining_amount IS
'Оставшаяся сумма к оплате. Всегда неотрицательна.';

COMMENT ON COLUMN order_balances.calculated_status IS 
'Статус заказа, рассчитанный в реальном времени. Имеет приоритет над кэшированным полем в таблице orders.';

-- endregion

-- endregion

-- region Обработка

-- region Защита неизменяемости журнала (Immutability Guard)

-- Генерирует исключение при любой попытке изменить или удалить существующие записи.
-- Это гарантирует целостность финансового аудита.
CREATE OR REPLACE FUNCTION function_prevent_ledger_modification()
RETURNS TRIGGER AS $$
BEGIN
    RAISE EXCEPTION 
        'Таблица ledger_entries неизменяема. Операция % запрещена для обеспечения аудиторского следа.', 
        TG_OP;
END;
$$ LANGUAGE plpgsql;

COMMENT ON FUNCTION function_prevent_ledger_modification() IS 
'Гарантирует неизменяемость финансового журнала, запрещая UPDATE и DELETE операции.';

-- Блокирует любые деструктивные операции (UPDATE/DELETE) в журнале операций.
CREATE TRIGGER trigger_ledger_immutability_guard
    BEFORE UPDATE OR DELETE ON ledger_entries
    FOR EACH ROW
    EXECUTE FUNCTION function_prevent_ledger_modification();

COMMENT ON TRIGGER trigger_ledger_immutability_guard ON ledger_entries IS 
'Защитный механизм, предотвращающий любое изменение исторических финансовых данных.';

-- endregion

-- region Синхронизация состояния заказа

-- Автоматически синхронизирует кэшированный статус заказа (orders.current_status) 
-- на основе записей в финансовом журнале (ledger_entries).
CREATE OR REPLACE FUNCTION function_sync_order_status_from_ledger()
RETURNS TRIGGER AS $$
DECLARE
    order_target_amount    NUMERIC(14,2);
    total_paid_amount      NUMERIC(14,2);
    calculated_new_status  order_status_type;
    cached_old_status      order_status_type;
BEGIN
    -- 1. Пессимистическая блокировка строки заказа для предотвращения "состояния гонки"
    -- при одновременной обработке нескольких транзакций по одному заказу.
    SELECT total_amount, current_status
      INTO order_target_amount, cached_old_status
      FROM orders
     WHERE id = NEW.order_id
       FOR UPDATE;

    -- 2. Расчёт актуальной суммы оплат из неизменяемого журнала (источник истины).
    SELECT COALESCE(SUM(amount), 0)
      INTO total_paid_amount
      FROM ledger_entries
     WHERE order_id = NEW.order_id;

    -- 3. Логика определения бизнес-статуса (идентична логике в представлении order_balances).
    IF total_paid_amount <= 0 THEN
        calculated_new_status := 'unpaid';
    ELSIF total_paid_amount < order_target_amount THEN
        calculated_new_status := 'partially_paid';
    ELSIF total_paid_amount = order_target_amount THEN
        calculated_new_status := 'paid';
    ELSE
        -- В случае переплаты выставляем соответствующий защитный статус.
        calculated_new_status := 'overpaid';
    END IF;

    -- 4. Обновление только при реальном изменении статуса для оптимизации операций ввода-вывода.
    IF cached_old_status IS DISTINCT FROM calculated_new_status THEN
        UPDATE orders
           SET current_status = calculated_new_status,
               updated_at     = CURRENT_TIMESTAMP
         WHERE id = NEW.order_id;
    END IF;

    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Срабатывает после каждой вставки в ledger_entries.
-- Гарантирует, что кэшированный статус заказа всегда отражает реальное финансовое положение.
CREATE TRIGGER trigger_ledger_after_insert_sync_status
    AFTER INSERT ON ledger_entries
    FOR EACH ROW
    EXECUTE FUNCTION function_sync_order_status_from_ledger();

COMMENT ON FUNCTION function_sync_order_status_from_ledger() IS 
'Защитный слой консистентности. Автоматически поддерживает orders.current_status в актуальном состоянии.';

-- endregion

/*
ВАЖНО:

В данной схеме намеренно отсутствует триггер или функция,
автоматически создающая записи в финансовом журнале (ledger_entries)
на основании появления успешного статуса платежа
в журнале статусов (payment_status_logs).

Добавление денежных операций в финансовый журнал относится
к бизнес-логике приложения и находится под управлением сервисного слоя.

Такое разделение сделано осознанно:

    - финансовый журнал фиксирует подтверждённые бизнес-события,
    а не технические изменения статусов;

    - правила учёта денежных средств могут зависеть от контекста
    (тип платежа, частичный платёж, повторные попытки, компенсации);

    - сервисный слой обеспечивает идемпотентность,
    согласование с внешними системами и контроль сценариев ошибок;

    - база данных выполняет роль надёжного хранилища фактов,
    но не содержит прикладной бизнес-логики.

Это решение предотвращает неявные побочные эффекты,
упрощает сопровождение системы и делает поток денежных операций
явно управляемым и трассируемым на уровне приложения.
*/

-- endregion
