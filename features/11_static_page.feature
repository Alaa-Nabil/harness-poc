@REQ-10
Feature: Static page smoke checks
  The visual and interactive behaviour is checked by hand (see docs/traceability.md). These scenarios check what can be
  verified without a browser: the files are served, are self-contained and carry the accessibility markers.

  Background:
    Given the server is running

  @NFR-1 @NFR-6
  Scenario Outline: The page files are served and make no external requests
    When I send GET "<path>"
    Then the status is 200
    And the response has no external URLs and no cookies

    Examples:
      | path        |
      | /           |
      | /style.css  |
      | /app.js     |

  @AC-10.1
  Scenario: Labels and focus
    When I send GET "/"
    Then the response contains 'lang="en"'
    And the response contains 'name="viewport"'
    When I send GET "/style.css"
    Then the response contains ':focus-visible'

  @AC-10.2
  Scenario: Charts have a text alternative
    When I send GET "/app.js"
    Then the response contains 'sr-only'
    And the response contains '<table class="sr-only"'

  @AC-10.3
  Scenario: The layout adapts at 768 px
    When I send GET "/style.css"
    Then the response contains '@media (max-width: 767px)'

  @AC-10.4
  Scenario: The theme follows the setting and the system preference
    When I send GET "/app.js"
    Then the response contains 'prefers-color-scheme'
    When I send GET "/style.css"
    Then the response contains '[data-theme="dark"]'

  @NFR-5
  Scenario: The port comes from the environment
    Then the server reads the PORT environment variable
