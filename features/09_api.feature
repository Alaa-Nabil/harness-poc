@REQ-9
Feature: HTTP API
  The page and integrators use the same JSON API. These scenarios start the real server.

  Background:
    Given the server is running

  @AC-9.3
  Scenario: Health check
    When I send GET "/healthz"
    Then the status is 200
    And the JSON field "status" is "ok"

  @AC-9.3 @AC-8.2
  Scenario: The sample dataset is served
    When I send GET "/api/sample"
    Then the status is 200
    And the JSON field "month" is "2026-11"
    And the JSON list "transactions" has 25 items
    And the JSON list "recurring" has 2 items
    And the JSON list "goals" has 2 items
    And the JSON field "budgets.2026-11.Transport" is "150.00"

  @AC-9.1 @AC-9.5
  Scenario: The report of the sample month over HTTP
    When I post the sample data to "/api/report" for month "2026-11"
    Then the status is 200
    And the JSON field "kpis.income" is "5000.00"
    And the JSON field "kpis.expenses" is "2206.54"
    And the JSON field "kpis.net" is "2793.46"
    And the JSON field "kpis.savings_rate" is "55.9"
    And the JSON field "kpis.changes.expenses" is "15.8"
    And the JSON field "budgets.lines.2.category" is "Transport"
    And the JSON field "budgets.lines.2.status" is "over"
    And the JSON field "budgets.lines.2.percent" is "110.0"
    And the JSON field "alerts.0" is "Transport is over budget by 15.00"
    And the JSON field "goals.0.projected_month" is "2027-06"
    And the JSON list "recurring_transactions" has 2 items
    And the JSON list "series" has 6 items
    And every money value in the report is a string with 2 decimals

  @AC-9.1
  Scenario: The report accepts amounts written as numbers
    When I send POST "/api/report" with JSON:
      """
      {"month": "2026-11", "transactions": [
        {"id": "a", "date": "2026-11-02", "description": "Lunch", "category": "Food", "amount": 12.5, "type": "expense"}],
       "recurring": [], "budgets": {}, "goals": []}
      """
    Then the status is 200
    And the JSON field "kpis.expenses" is "12.50"

  @AC-9.2
  Scenario: Import preview over HTTP
    When I send POST "/api/import/preview" with JSON:
      """
      {"csv": "date,description,category,amount,type\n2026-11-28,Cinema,Entertainment,24.00,expense\n2026-11-31,Bad,Food,1.00,expense\n", "existing": []}
      """
    Then the status is 200
    And the JSON list "valid" has 1 items
    And the JSON field "duplicates" is "0"
    And the JSON field "errors.0.row" is "3"
    And the JSON field "errors.0.message" is "2026-11-31 is not a real date"

  @AC-9.4
  Scenario Outline: Invalid input is a 400 with the path of the problem
    When I send POST "/api/report" with JSON:
      """
      <body>
      """
    Then the status is 400
    And the first error path is "<path>" with message "<message>"

    Examples:
      | body                                                                                                          | path                     | message                                  |
      | {"month": "2026-13", "transactions": [], "recurring": [], "budgets": {}, "goals": []}                           | month                    | month must be written YYYY-MM            |
      | {"transactions": [], "recurring": [], "budgets": {}, "goals": []}                                               | month                    | month is required                        |
      | {"month": "2026-11", "transactions": {}, "recurring": [], "budgets": {}, "goals": []}                           | transactions             | transactions must be a list              |
      | {"month": "2026-11", "transactions": [{"id": "a", "date": "2026-02-30", "description": "x", "category": "Food", "amount": "1.00", "type": "expense"}], "recurring": [], "budgets": {}, "goals": []} | transactions.0.date | 2026-02-30 is not a real date |
      | {"month": "2026-11", "transactions": [{"id": "a", "date": "2026-11-02", "description": "x", "category": "Food", "amount": "0", "type": "expense"}], "recurring": [], "budgets": {}, "goals": []} | transactions.0.amount | amount must be greater than 0 |
      | {"month": "2026-11", "transactions": [], "recurring": [], "budgets": {"2026-11": {"Food": "-1.00"}}, "goals": []} | budgets.2026-11.Food    | limit must be 0.00 or more               |
      | {"month": "2026-11", "transactions": [], "recurring": [], "budgets": {}, "goals": [{"id": "g", "name": "", "target": "5.00", "saved": "0", "monthly": "0"}]} | goals.0.name | name must have 1 to 40 characters |

  @AC-9.4
  Scenario: A body that is not JSON is a 400
    When I send POST "/api/report" with the raw body "not json"
    Then the status is 400
    And the first error path is "body" with message "body must be valid JSON"

  @AC-9.4
  Scenario: A body above 1 MB is a 413
    When I send POST "/api/report" with a body of 1048577 bytes
    Then the status is 413

  @AC-9.4
  Scenario: Unknown paths are 404 and wrong methods are 405
    When I send GET "/api/nothing"
    Then the status is 404
    When I send GET "/api/report"
    Then the status is 405

  @AC-1.1 @AC-1.2
  Scenario: Validate a transaction over HTTP
    When I send POST "/api/transactions/validate" with JSON:
      """
      {"transaction": {"date": "2026-11-02", "description": "Pay", "category": "Food", "amount": "5.00", "type": "income"}}
      """
    Then the status is 400
    And the first error path is "transaction.category" with message "Food is an expense category and cannot be used for income"

  @AC-7.5
  Scenario: CSV export over HTTP
    When I send POST "/api/export/csv" with JSON:
      """
      {"transactions": [{"id": "a", "date": "2026-11-02", "description": "Lunch, big", "category": "Food", "amount": "12.50", "type": "expense", "note": ""}]}
      """
    Then the status is 200
    And the response is CSV and contains the line 'date,description,category,amount,type,note'
    And the response is CSV and contains the line '2026-11-02,"Lunch, big",Food,12.50,expense,'

  @NFR-2
  Scenario: The report is fast for 5000 transactions and 50 recurring rules
    Given a dataset with 5000 transactions and 50 recurring rules
    When I post that dataset to "/api/report" for month "2026-11"
    Then the status is 200
    And the response arrived in under 300 ms
