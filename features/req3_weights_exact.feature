@REQ-3
Feature: Record expenses split by weights or exact amounts
  As an organiser I want some expenses split unevenly.

  Background:
    Given a group "Ana, Bo, Cy"

  @AC-3.1 @BR-3
  Scenario: Weights divide the amount in proportion
    Given an expense "Hotel" of "10.00" paid by "Ana" split by weights "Ana 2, Bo 1"
    When I settle up
    Then the shares of expense 1 are "Ana 6.67, Bo 3.33"

  @AC-3.1 @BR-3
  Scenario: Weights that divide exactly
    Given an expense "Fuel" of "60.00" paid by "Cy" split by weights "Ana 1, Bo 1, Cy 4"
    When I settle up
    Then the shares of expense 1 are "Ana 10.00, Bo 10.00, Cy 40.00"

  @AC-3.1 @BR-3
  Scenario: Equal weights behave like an equal split
    Given an expense "Dinner" of "10.00" paid by "Ana" split by weights "Ana 1, Bo 1, Cy 1"
    When I settle up
    Then the shares of expense 1 are "Ana 3.34, Bo 3.33, Cy 3.33"

  @AC-3.1 @BR-3
  Scenario: Leftover cents go to the largest fractional remainders
    Given an expense "Rent" of "100.00" paid by "Ana" split by weights "Ana 1, Bo 6, Cy 6"
    When I settle up
    Then the shares of expense 1 are "Ana 7.69, Bo 46.16, Cy 46.15"

  @AC-3.1 @BR-3
  Scenario: Two leftover cents go to the two largest remainders
    Given an expense "Rent" of "100.00" paid by "Ana" split by weights "Ana 3, Bo 3, Cy 1"
    When I settle up
    Then the shares of expense 1 are "Ana 42.86, Bo 42.86, Cy 14.28"

  @AC-3.1 @BR-3
  Scenario: The largest remainder wins over listing order
    Given an expense "Rent" of "0.10" paid by "Ana" split by weights "Ana 1, Bo 2, Cy 4"
    When I settle up
    Then the shares of expense 1 are "Ana 0.01, Bo 0.03, Cy 0.06"

  @AC-3.1
  Scenario Outline: Weight limits
    Given an expense "Hotel" of "10.00" paid by "Ana" split by weights "Ana <weight>, Bo 1"
    When I settle up
    Then the request is <outcome>

    Examples:
      | weight | outcome  |
      | 1      | accepted |
      | 100    | accepted |
      | 0      | rejected |
      | 101    | rejected |
      | 1.5    | rejected |
      | -2     | rejected |

  @AC-3.1
  Scenario: A bad weight is explained
    Given an expense "Hotel" of "10.00" paid by "Ana" split by weights "Ana 0, Bo 1"
    When I settle up
    Then there is an error at "expenses[0].split.weights.Ana" saying "whole number from 1 to 100"

  @AC-3.2
  Scenario: Exact shares that add up are accepted
    Given an expense "Dinner" of "120.00" paid by "Cy" split exactly "Ana 20.00, Bo 30.00, Cy 70.00"
    When I settle up
    Then the request is accepted
    And the shares of expense 1 are "Ana 20.00, Bo 30.00, Cy 70.00"

  @AC-3.2
  Scenario: Exact shares that add up to too little are rejected with the difference
    Given an expense "Dinner" of "120.00" paid by "Cy" split exactly "Ana 20.00, Bo 30.00, Cy 69.99"
    When I settle up
    Then there is an error at "expenses[0].split.shares" saying "difference 0.01"

  @AC-3.2
  Scenario: Exact shares that add up to too much are rejected with the difference
    Given an expense "Dinner" of "120.00" paid by "Cy" split exactly "Ana 50.00, Bo 50.00, Cy 50.50"
    When I settle up
    Then there is an error at "expenses[0].split.shares" saying "difference -30.50"

  @AC-3.2
  Scenario: An exact share must be a valid amount
    Given an expense "Dinner" of "10.00" paid by "Cy" split exactly "Ana 5.001, Bo 4.99"
    When I settle up
    Then there is an error at "expenses[0].split.shares.Ana" saying "2 decimal places"

  @AC-3.2
  Scenario: Exact shares for people outside the group are rejected
    Given an expense "Dinner" of "10.00" paid by "Cy" split exactly "Ana 5.00, Zed 5.00"
    When I settle up
    Then there is an error at "expenses[0].split.shares.Zed" saying "not in the group"
