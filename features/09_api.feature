@REQ-10
Feature: JSON API
  The same calculations are available through a stateless JSON API (these scenarios run over HTTP).

  Background:
    Given requests go over HTTP
    And the sample account

  @AC-10.1
  Scenario: Health check
    When I GET "/healthz"
    Then the request succeeds
    And the result "status" is "ok"

  @AC-10.1 @AC-9.2
  Scenario: The sample endpoint returns the Rivera household with Sam selected
    When I GET "/api/sample"
    Then the request succeeds
    And the result "account.name" is "Rivera household"
    And the result "account.vat_rate" is "20"
    And the result "account.lines" has 2 items
    And the result "account.lines[0].name" is "Sam"
    And the result "account.lines[0].msisdn" is "0700 555 0101"
    And the result "account.lines[1].name" is "Mia"
    And the result "account.usage" has 46 items
    And the result "account.lines[0].addons" has 0 items
    And the result "as_of" is "2026-11-20"
    And the result "selected_line" is "0700 555 0101"

  @REQ-10 @BR-5
  Scenario: The catalog lists plans and add-ons for the page
    When I GET "/api/catalog"
    Then the request succeeds
    And the result "plans" has 3 items
    And the result "plans[1].monthly_fee" is "20.00"
    And the result "addons[0].name" is "Data Boost 10 GB"
    And the result "addons[2].price" is "15.00"
    And the result "max_per_cycle" is "3"

  @AC-10.2
  Scenario: Bill of one line
    When I POST "/api/bill" with body:
      """
      {"account": "$account", "line": "0700 555 0101", "cycle": "2026-10"}
      """
    Then the request succeeds
    And the result "total" is "30.35"
    And the result "name" is "Sam"

  @AC-10.2
  Scenario: Without a line the account bill with each line's bill is returned
    When I POST "/api/bill" with body:
      """
      {"account": "$account", "cycle": "2026-10"}
      """
    Then the request succeeds
    And the result "total" is "72.35"
    And the result "lines[0].total" is "30.35"
    And the result "lines[1].total" is "42.00"

  @AC-10.3
  Scenario: Overview of one line
    When I POST "/api/overview" with body:
      """
      {"account": "$account", "line": "0700 555 0101", "as_of": "2026-11-20"}
      """
    Then the request succeeds
    And the result "estimate.total" is "86.28"
    And the result "cycle.days_left" is "10"
    And the result "alerts" has 4 items
    And the result "suggestions" has 2 items

  @AC-10.4
  Scenario: Plan advice
    When I POST "/api/advisor" with body:
      """
      {"account": "$account", "line": "0700 555 0102", "as_of": "2026-11-20"}
      """
    Then the request succeeds
    And the result "recommended" is "start5"
    And the result "saving" is "25.00"

  @AC-10.5
  Scenario: Import preview
    When I POST "/api/usage/import/preview" with body:
      """
      {"account": "$account", "csv": "timestamp,line,type,zone,quantity\n2026-11-19T08:30:00,0700 555 0101,data,home,512\n2026-11-19T08:30:00,0700 555 0101,data,home,512\n"}
      """
    Then the request succeeds
    And the result "valid" is "1"
    And the result "duplicates" is "1"
    And the result "errors" has 0 items

  @AC-10.6
  Scenario: Value formats
    When I POST "/api/overview" with body:
      """
      {"account": "$account", "line": "0700 555 0101", "as_of": "2026-11-20"}
      """
    Then the result "estimate.total" is of type "string"
    And the result "forecast.projected_charges.data" is of type "string"
    And the result "used.data_mb" is of type "integer"
    And the result "used.minutes" is of type "integer"
    And the result "used.sms" is of type "integer"
    And the result "percent.data" is of type "string"
    And the result "percent.sms" is of type "null"
    And the result "allowances.sms" is of type "null"

  @AC-10.6
  Scenario Outline: Invalid input gives HTTP 400 with a list of errors
    When I POST "/api/<endpoint>" with body:
      """
      <body>
      """
    Then the request fails with status 400
    And the error at "<path>" says "<message>"

    Examples:
      | endpoint | body                                                                     | path    | message                                          |
      | bill     | {"cycle": "2026-10"}                                                     | account | account is required                              |
      | bill     | {"account": "$account", "cycle": "2026-13"}                              | cycle   | cycle must look like YYYY-MM                     |
      | bill     | {"account": "$account"}                                                  | cycle   | cycle is required                                |
      | bill     | {"account": "$account", "line": "0700 555 0199", "cycle": "2026-10"}     | line    | line 0700 555 0199 is not on this account        |
      | overview | {"account": "$account", "line": "0700 555 0101"}                         | as_of   | as_of is required                                |
      | overview | {"account": "$account", "line": "0700 555 0101", "as_of": "2026-02-30"}  | as_of   | as_of must be a real date YYYY-MM-DD             |
      | overview | {"account": "$account", "as_of": "2026-11-20"}                           | line    | line is required                                 |
      | advisor  | {"account": "$account", "line": "0700 555 0101", "as_of": "20.11.2026"}  | as_of   | as_of must be a real date YYYY-MM-DD             |
      | usage/import/preview | {"account": "$account"}                                      | csv     | csv is required                                  |

  @AC-10.6
  Scenario: A body that is not JSON is rejected
    When I POST "/api/bill" with the raw body "not json"
    Then the request fails with status 400
    And the error at "body" says "Request body must be valid JSON"

  @AC-10.6
  Scenario: A body of more than 1 MB is rejected with 413
    When I POST "/api/bill" with a body of 1100000 bytes
    Then the request fails with status 413

  @AC-10.6
  Scenario: A CSV file above 1 MB is rejected with 413
    When I POST "/api/usage/import/preview" with a body of 1100000 bytes
    Then the request fails with status 413

  @AC-10.6
  Scenario: A usage record in the account is validated
    When I POST "/api/bill" with body:
      """
      {"account": {"name": "X", "vat_rate": 20, "lines": [{"msisdn": "0700 555 0001", "name": "A", "start_date": "2026-01-01", "plan_history": [{"plan": "start5", "from": "2026-01-01"}], "addons": []}], "usage": [{"timestamp": "2026-11-01T10:00:00", "line": "0700 555 0001", "type": "video", "zone": "home", "quantity": 5}]}, "cycle": "2026-11"}
      """
    Then the request fails with status 400
    And the error at "account.usage[0].type" says "type must be data, voice or sms"

  @AC-10.6
  Scenario: Unknown paths give 404
    When I GET "/api/nothing"
    Then the request fails with status 404

  @AC-10.6
  Scenario: A GET on a POST endpoint gives 405
    When I GET "/api/bill"
    Then the request fails with status 405

  @AC-9.1
  Scenario: The server stores nothing between calls
    When I POST "/api/addon/add" with body:
      """
      {"account": "$account", "line": "0700 555 0101", "addon": "talk_500", "cycle": "2026-11"}
      """
    Then the request succeeds
    When I POST "/api/overview" with body:
      """
      {"account": "$account", "line": "0700 555 0101", "as_of": "2026-11-20"}
      """
    Then the result "allowances.minutes" is "1000"
    When I GET "/api/sample"
    Then the result "account.lines[0].addons" has 0 items

  @NFR-5
  Scenario: The server sets no cookies
    When I GET "/api/sample"
    Then the response sets no cookies

  @NFR-2
  Scenario: Bill and overview answer in under 300 ms for 10,000 usage records
    Given the account has 10000 generated usage records for "Sam"
    When I request the bill of "Sam" for cycle "2026-10"
    Then the request succeeds
    And the response took less than 300 ms
    When I request the overview of "Sam"
    Then the request succeeds
    And the response took less than 300 ms
    When I request the plan advice for "Sam"
    Then the response took less than 300 ms

  @NFR-4
  Scenario Outline: The port comes from the PORT environment variable
    Then with PORT "<env>" the server port is <port>

    Examples:
      | env   | port |
      | 12345 | 12345 |
      |       | 8000  |
      | abc   | 8000  |
