@REQ-6
Feature: Use it in the browser
  As an organiser I want a single page to do everything. The behaviour in the browser is checked manually (see
  docs/traceability.md); these scenarios check what can be checked without a browser.

  Background:
    Given the server is running

  @AC-6.1
  Scenario: The page has all the sections and buttons
    When I get "/"
    Then the HTTP status is 200
    And the page contains "Settle up"
    And the page contains "Load example"
    And the page contains "Remove"
    And the page has sections "group", "expense-form", "expenses", "result"

  @AC-6.1
  Scenario: The expense form offers the three split types
    When I get "/"
    Then the page contains the split types "equal, weights, exact"

  @AC-6.4 @NFR-1
  Scenario: The page uses no external libraries or CDN
    When I get "/"
    Then the page loads nothing from another site
    And the page has no cookie or analytics code

  @AC-6.4
  Scenario: Every form field has a label
    When I get "/"
    Then every input, select and textarea in the page has a label

  @AC-6.2
  Scenario: The page has places to show errors next to the fields
    When I get "/"
    Then the page has error areas for the group and the expense form

  @AC-6.3
  Scenario: The example in the page is the worked example
    When I get "/"
    Then the page example matches the worked example
