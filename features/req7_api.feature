@REQ-7
Feature: Use it as an API
  As an integrator I want the same calculation over HTTP.

  Background:
    Given the server is running

  @AC-7.1 @BR-7
  Scenario: Settle the worked example over HTTP
    When I post the worked example to "/api/settle"
    Then the HTTP status is 200
    And the JSON has balances for "Ana, Bo, Cy, Dee"
    And the JSON payments are:
      | from | to  | amount |
      | Cy   | Ana | 113.33 |
      | Bo   | Ana | 83.34  |
      | Dee  | Ana | 53.33  |

  @AC-7.4
  Scenario: Amounts in the response are strings with two decimals
    When I post the worked example to "/api/settle"
    Then every amount in the JSON response is a string with exactly 2 decimals

  @AC-7.4
  Scenario: A number instead of a string amount is rejected
    When I post this JSON to "/api/settle":
      """
      {"group": ["Ana", "Bo"], "expenses": [{"description": "x", "amount": 12.5, "payer": "Ana",
        "split": {"type": "equal", "participants": ["Ana", "Bo"]}}]}
      """
    Then the HTTP status is 400
    And the JSON errors include path "expenses[0].amount"

  @AC-7.2
  Scenario: Invalid input returns a list of errors and nothing else
    When I post this JSON to "/api/settle":
      """
      {"group": ["Ana"], "expenses": [{"description": "", "amount": "0.00", "payer": "Zed",
        "split": {"type": "equal", "participants": ["Ana"]}}]}
      """
    Then the HTTP status is 400
    And the JSON errors include path "group"
    And the JSON errors include path "expenses[0].description"
    And the JSON errors include path "expenses[0].amount"
    And the JSON errors include path "expenses[0].payer"
    And every JSON error has a path and a message
    And the JSON has no balances or payments

  @AC-7.2
  Scenario Outline: Malformed requests are rejected with 400
    When I post the raw body <body> to "/api/settle"
    Then the HTTP status is 400
    And every JSON error has a path and a message

    Examples:
      | body                                         |
      | not json                                     |
      | []                                           |
      | {}                                           |
      | {"group": "Ana", "expenses": []}             |
      | {"group": ["Ana", "Bo"], "expenses": {}}     |
      | {"group": [1, 2], "expenses": []}            |

  @AC-7.2
  Scenario: An unknown split type is rejected
    When I post this JSON to "/api/settle":
      """
      {"group": ["Ana", "Bo"], "expenses": [{"description": "x", "amount": "1.00", "payer": "Ana",
        "split": {"type": "magic"}}]}
      """
    Then the HTTP status is 400
    And the JSON errors include path "expenses[0].split.type"

  @AC-7.3
  Scenario: Health check
    When I get "/healthz"
    Then the HTTP status is 200
    And the JSON field "status" is "ok"

  @NFR-3
  Scenario: A body above 100 KB is rejected
    When I post a body of 102401 bytes to "/api/settle"
    Then the HTTP status is 413

  @NFR-3
  Scenario: A body of exactly 100 KB is not rejected for size
    When I post a body of 102400 bytes to "/api/settle"
    Then the HTTP status is 400

  @NFR-6
  Scenario: No cookies are set
    When I post the worked example to "/api/settle"
    Then the response sets no cookies

  @NFR-2
  Scenario: A large request is answered quickly
    When I post a generated group of 20 people with 200 expenses to "/api/settle"
    Then the HTTP status is 200
    And the answer took less than 200 milliseconds

  @AC-7.1
  Scenario: Unknown paths and wrong methods
    When I get "/nope"
    Then the HTTP status is 404
    When I get "/api/settle"
    Then the HTTP status is 405
