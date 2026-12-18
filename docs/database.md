# Структура базы данных

[Исполняемая схема](../app/schema.sql) и [запрос отчётности](../app/reporting.sql).

```mermaid
erDiagram
  products ||--o{ receipts : product
  products ||--o{ sales : product
  marketplaces ||--o{ sales : market
  sales ||--|{ expenses : sale
  sales ||--|{ allocations : sale
  receipts ||--o{ allocations : receipt
```

В демо одна строка поступления является одной партией, одна продажа содержит один товар. При нескольких позициях можно добавить общий идентификатор документа. Цена берётся из неизменяемой партии. Расходы хранятся положительными суммами по видам. В запросе расходы и FIFO агрегируются по отдельности, иначе две партии и три начисления дали бы шесть строк.

При записи SQLite блокирует конкурирующих писателей через BEGIN IMMEDIATE. Алгоритм заново распределяет продажи товара по партиям в порядке даты и ID, исключая будущие партии. Дефицит на любой дате откатывает всю операцию. Остатки рассчитываются вычитанием списаний до выбранной даты включительно. Валовая прибыль равна выручке за вычетом FIFO. В показателе прибыли дополнительно вычтены расходы. Маржа считается по общим суммам, при нулевой выручке возвращается null.

## Проект расширения

| Таблица | Ключевые поля и ограничения |
|---|---|
| seller_accounts | id, marketplace_id, external_account_id |
| marketplace_products | account_id, external_sku, product_id. Уникальна пара кабинета и артикула |
| integration_events | account_id, type, external_line_id, revision, payload, hash. Версии сохраняются отдельно |
| sync_runs | account_id, period, cursor, status, counts, totals |
| returns | id, sale_id, returned_at, quantity, condition |
| return_allocations | return_id, sale_id, receipt_id, quantity. Ссылка на исходное распределение |
| financial_operations | account_id, sale_id, return_id, type, amount, occurred_at, event_id |

При возврате восстановить стоимость из исходных списаний и проверить, что возвращённое количество не превышает проданное. Годный товар становится доступен для последующих продаж с даты возврата. Брак переносится в отдельный статус. Денежное сторно и фактические расходы на обратную доставку оформить отдельными операциями.

## Схема промышленной версии

В этой модели одна строка продажи соответствует одному товару. Внешние идентификаторы уникальны в пределах кабинета. Продажа ссылается на размещение товара, а закупки на внутренний товар. Пунктиром обозначены неидентифицирующие связи. Новые сущности ниже относятся к следующему этапу.

```mermaid
erDiagram
  marketplaces ||--o{ seller_accounts : hosts
  seller_accounts ||--o{ marketplace_products : lists
  products ||--o{ marketplace_products : maps
  products ||--o{ receipts : received
  marketplace_products ||--o{ sales : sold
  receipts ||--o{ allocations : supplies
  sales ||--|{ allocations : consumes
  sales ||--o{ returns : reversed
  returns ||--|{ return_allocations : restores
  allocations ||--o{ return_allocations : traces
  seller_accounts ||--o{ sync_runs : schedules
  sync_runs ||--o{ integration_events : imports
  integration_events |o..o{ sales : creates
  integration_events |o..o{ returns : records
  integration_events |o..o{ financial_operations : posts
  sales |o..o{ financial_operations : charges
  returns |o..o{ financial_operations : refunds
  seller_accounts ||--o{ financial_operations : owns
```

При переносе из демо следует сопоставить товары с размещениями, перенести expenses в financial_operations и сверить суммы. До завершения сопоставления не включать строки с неизвестными артикулами в подтверждённый отчёт.

## Исправления в прототипе

PUT /api/sales/{key} и PUT /api/receipts/{key} принимают те же поля, что создание. Идентификатор сохраняется. При смене товара заново рассчитываются обе истории. Нехватка на любой последующей дате возвращает HTTP 409 и отменяет изменения операции, расходов и распределений.
