@REQ-9 @REQ-11
Feature: Persistence, sample data and page structure
  The browser keeps the data; the page follows the visual, usability and accessibility rules.
  Behaviour that needs a real browser (focus trap, layout at 768 px, contrast in the rendered page) is listed in
  docs/traceability.md as a manual check; the scenarios here check the page source for the rules that can be read.

  @AC-9.1
  Scenario: The page keeps its data in localStorage and the server keeps nothing
    Then the file "static/app.js" contains "localStorage.setItem"
    And the file "static/app.js" contains "localStorage.getItem"
    And the file "server.py" does not contain "open("

  @AC-9.2
  Scenario: Load sample data fills the account and selects Sam
    Then the file "static/app.js" contains "/api/sample"
    And the file "static/app.js" contains "selected_line"
    And the file "static/index.html" contains "Load sample data"

  @AC-9.2
  Scenario: The sample account has no add-ons and the as-of date 2026-11-20
    Given requests go over HTTP
    When I GET "/api/sample"
    Then the result "as_of" is "2026-11-20"
    And the result "account.lines[1].addons" has 0 items

  @NFR-1 @NFR-5
  Scenario: The page uses no external libraries, fonts, images, CDNs or analytics
    Then the static files make no external requests
    And the file "static/index.html" does not contain "cookie"
    And the file "static/app.js" does not contain "document.cookie"

  @NFR-1
  Scenario: The server uses only the standard library
    Then the Python files import only the standard library

  @REQ-11 @AC-11.1
  Scenario: Navigation tabs and a footer on every page
    Then the file "static/index.html" contains "Overview"
    And the file "static/index.html" contains "Usage"
    And the file "static/index.html" contains "Bills"
    And the file "static/index.html" contains "Add-ons"
    And the file "static/index.html" contains "Plans"
    And the file "static/index.html" contains "Settings"
    And the file "static/index.html" contains "Sample app with fictional data. Not a real operator service."

  @AC-11.1
  Scenario: Dialogs are modal (focus trap and Esc come from the dialog element) and fields have labels
    Then the file "static/app.js" contains "showModal()"
    And the file "static/app.js" contains "<label"
    And the file "static/style.css" contains ":focus-visible"
    And the file "static/index.html" contains "<dialog"

  @AC-11.2
  Scenario: Charts and rings have a text alternative
    Then the file "static/app.js" contains "role="
    And the file "static/app.js" contains "aria-label"
    And the file "static/app.js" contains "sr-only"

  @AC-11.3
  Scenario: The layout adapts at 768 px and the theme follows the setting
    Then the file "static/style.css" contains "max-width: 767px"
    And the file "static/style.css" contains "prefers-color-scheme: dark"
    And the file "static/style.css" contains "data-theme"
    And the file "static/index.html" contains "viewport"

  @REQ-11
  Scenario: The brand colours of section 4.1 are used
    Then the file "static/style.css" contains "#E60000"
    And the file "static/style.css" contains "#25282B"
    And the file "static/style.css" contains "#F2F2F2"
    And the file "static/style.css" contains "#007C92"
    And the file "static/style.css" contains "#FECB00"
    And the file "static/style.css" contains "#008A00"
    And the file "static/style.css" contains "#1A1A1A"
    And the file "static/style.css" contains "#262626"
    And the file "static/style.css" contains "#FF4D4D"
    And the file "static/style.css" contains "border-radius: 16px"
    And the file "static/style.css" contains "tabular-nums"

  @REQ-11
  Scenario: The logo is an own SVG and the product name is MyTelco
    Then the file "static/index.html" contains "MyTelco"
    And the file "static/index.html" contains "<svg"

  @NFR-6
  Scenario: The README explains how to run, test and call the API
    Then the file "README.md" contains "python server.py"
    And the file "README.md" contains "gherkin_lite.py"
    And the file "README.md" contains "curl"
