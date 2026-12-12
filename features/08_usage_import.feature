@REQ-8
Feature: Usage import
  A CSV file of usage records is validated row by row and previewed before it is imported.

  Background:
    Given the sample account

  @AC-8.1 @AC-8.2 @AC-8.3 @AC-10.5
  Scenario: Preview of the example file (worked example 8.4)
    When I preview the usage import of this file:
      """
      timestamp,line,type,zone,quantity
      2026-11-19T08:30:00,0700 555 0101,data,home,512
      2026-11-19T08:30:00,0700 555 0101,data,home,512
      2026-11-19T12:05:10,0700 555 0101,voice,zone2,95
      2026-11-19T13:00:00,0700 555 0199,sms,home,1
      2026-11-31T09:00:00,0700 555 0102,data,home,100
      2026-11-19T18:45:00,0700 555 0102,video,home,10
      """
    Then the request succeeds
    And the result "valid" is "2"
    And the result "valid_rows[*]" is the list:
      | value |
      | 2     |
      | 4     |
    And the result "duplicates" is "1"
    And the result "duplicate_rows[*]" is the list:
      | value |
      | 3     |
    And the result "errors" has 3 items
    And the result "errors[0].row" is "5"
    And the result "errors[0].message" is "line 0700 555 0199 is not on this account"
    And the result "errors[1].row" is "6"
    And the result "errors[1].message" is "2026-11-31T09:00:00 is not a real date and time"
    And the result "errors[2].row" is "7"
    And the result "errors[2].message" is "type must be data, voice or sms"

  @AC-8.2 @AC-8.3 @AC-9.1
  Scenario: After the import Sam has used 17,920 MB and a zone 2 voice charge of 3.00 (worked example 8.4)
    When I import this usage file:
      """
      timestamp,line,type,zone,quantity
      2026-11-19T08:30:00,0700 555 0101,data,home,512
      2026-11-19T08:30:00,0700 555 0101,data,home,512
      2026-11-19T12:05:10,0700 555 0101,voice,zone2,95
      2026-11-19T13:00:00,0700 555 0199,sms,home,1
      2026-11-31T09:00:00,0700 555 0102,data,home,100
      2026-11-19T18:45:00,0700 555 0102,video,home,10
      """
    Then the result "imported" is "2"
    When I request the overview of "Sam"
    Then the result "used.data_mb" is "17920"
    And the result "percent.data" is "87.5"
    And the result "zone2.charge" is "3.00"
    When I request the bill of "Sam" for cycle "2026-11"
    Then the bill line "Zone 2 voice" shows quantity "2" unit "minutes" at rate "1.50" and amount "3.00"

  @AC-8.2
  Scenario: Rows with errors are not imported
    When I import this usage file:
      """
      timestamp,line,type,zone,quantity
      2026-11-19T13:00:00,0700 555 0199,sms,home,1
      """
    Then the result "imported" is "0"
    When I request the overview of "Sam"
    Then the result "used.sms" is "30"

  @AC-8.1
  Scenario: Columns may be in any order
    When I preview the usage import of this file:
      """
      quantity,type,zone,line,timestamp
      512,data,home,0700 555 0101,2026-11-19T08:30:00
      """
    Then the result "valid" is "1"
    And the result "errors" has 0 items

  @AC-8.1
  Scenario: A missing column is reported on the header row
    When I preview the usage import of this file:
      """
      timestamp,line,type,quantity
      2026-11-19T08:30:00,0700 555 0101,data,512
      """
    Then the result "valid" is "0"
    And the result "errors[0].row" is "1"
    And the result "errors[0].message" is "missing column: zone"

  @AC-8.1
  Scenario: An empty file is rejected
    When I preview the usage import of this file:
      """
      """
    Then the request fails with status 400
    And the error at "csv" says "The file is empty"

  @AC-8.1
  Scenario: A file with only a header has nothing to import
    When I preview the usage import of this file:
      """
      timestamp,line,type,zone,quantity
      """
    Then the request succeeds
    And the result "valid" is "0"
    And the result "errors" has 0 items

  @AC-8.2
  Scenario Outline: Each field is validated
    When I preview the usage import of this file:
      """
      timestamp,line,type,zone,quantity
      <timestamp>,<line>,<type>,<zone>,<quantity>
      """
    Then the result "valid" is "0"
    And the result "errors[0].row" is "2"
    And the result "errors[0].message" is "<message>"

    Examples:
      | timestamp           | line          | type  | zone  | quantity | message                                       |
      | 2026-11-19T08:30:00 | 0700 555 0101 | data  | home  | 0        | quantity must be a whole number greater than 0 |
      | 2026-11-19T08:30:00 | 0700 555 0101 | data  | home  | -5       | quantity must be a whole number greater than 0 |
      | 2026-11-19T08:30:00 | 0700 555 0101 | data  | home  | 1.5      | quantity must be a whole number greater than 0 |
      | 2026-11-19T08:30:00 | 0700 555 0101 | data  | home  | abc      | quantity must be a whole number greater than 0 |
      | 2026-11-19T08:30:00 | 0700 555 0101 | data  | home  |          | quantity must be a whole number greater than 0 |
      | 2026-11-19T08:30:00 | 0700 555 0101 | data  | zone3 | 5        | zone must be home, zone1 or zone2             |
      | 2026-11-19T08:30:00 | 0700 555 0101 | video | home  | 5        | type must be data, voice or sms               |
      | 2026-11-19T08:30:00 | 0700 555 0100 | data  | home  | 5        | line 0700 555 0100 is not on this account     |
      | 2026-11-19 08:30:00 | 0700 555 0101 | data  | home  | 5        | 2026-11-19 08:30:00 is not a real date and time |
      | 2026-02-30T10:00:00 | 0700 555 0101 | data  | home  | 5        | 2026-02-30T10:00:00 is not a real date and time |
      | 2026-11-19T24:00:00 | 0700 555 0101 | data  | home  | 5        | 2026-11-19T24:00:00 is not a real date and time |
      | 2026-11-19          | 0700 555 0101 | data  | home  | 5        | 2026-11-19 is not a real date and time        |

  @AC-8.2
  Scenario: A row can have several errors
    When I preview the usage import of this file:
      """
      timestamp,line,type,zone,quantity
      2026-11-19T08:30:00,0700 555 0101,video,zone9,5
      """
    Then the result "errors" has 2 items

  @AC-8.2
  Scenario: A row with the wrong number of columns is reported
    When I preview the usage import of this file:
      """
      timestamp,line,type,zone,quantity
      2026-11-19T08:30:00,0700 555 0101,data,home
      """
    Then the result "errors[0].message" is "row has 4 columns, expected 5"

  @AC-8.2
  Scenario: Blank lines are skipped but still counted in row numbers
    When I preview the usage import of this file:
      """
      timestamp,line,type,zone,quantity

      2026-11-19T08:30:00,0700 555 0101,data,home,5
      2026-11-19T08:30:00,0700 555 0101,video,home,5
      """
    Then the result "valid_rows[*]" is the list:
      | value |
      | 3     |
    And the result "errors[0].row" is "4"

  @AC-8.3
  Scenario: A row identical to an existing record is a duplicate
    When I preview the usage import of this file:
      """
      timestamp,line,type,zone,quantity
      2026-11-03T12:00:00,0700 555 0101,data,home,4096
      """
    Then the result "valid" is "0"
    And the result "duplicates" is "1"
    And the result "duplicate_rows[0]" is "2"

  @AC-8.3
  Scenario: A row that differs in one field is not a duplicate
    When I preview the usage import of this file:
      """
      timestamp,line,type,zone,quantity
      2026-11-03T12:00:00,0700 555 0101,data,home,4097
      2026-11-03T12:00:00,0700 555 0101,data,zone1,4096
      """
    Then the result "valid" is "2"
    And the result "duplicates" is "0"

  @AC-8.3
  Scenario: Importing the same file twice adds nothing the second time
    When I import this usage file:
      """
      timestamp,line,type,zone,quantity
      2026-11-19T08:30:00,0700 555 0101,data,home,512
      """
    And I import this usage file:
      """
      timestamp,line,type,zone,quantity
      2026-11-19T08:30:00,0700 555 0101,data,home,512
      """
    Then the result "imported" is "0"
    And the result "duplicates" is "1"

  @AC-8.4
  Scenario: A file with exactly 10,000 rows is accepted
    When I preview an import file with 10000 valid rows
    Then the request succeeds
    And the result "valid" is "10000"

  @AC-8.4
  Scenario: A file with more than 10,000 rows is rejected
    When I preview an import file with 10001 valid rows
    Then the request fails with status 400
    And the error at "csv" says "The file has more than 10,000 rows"

  @AC-8.4
  Scenario: A file above 1 MB is rejected
    When I preview an import file of 1100000 bytes
    Then the request fails with status 400
    And the error at "csv" says "The file is larger than 1 MB"
