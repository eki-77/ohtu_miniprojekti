*** Settings ***
Resource  resource.robot
Suite Setup     Open And Configure Browser
Suite Teardown  Close Browser
Test Setup      Create Searchable References

*** Test Cases ***
Search Finds Reference By Title
    Search For  book
    ${page}=  Get Text  body
    Should Contain  ${page}  Book 1
    Should Not Contain  ${page}  Article 1
    Should Contain  ${page}  Current references count: 1

Search Without Matches Shows A Message
    Search For  asd
    ${page}=  Get Text  body
    Should Contain  ${page}  No references match your search.
    Should Not Contain  ${page}  Book 1
    Should Not Contain  ${page}  Article 1

Year Slider Filters References By Year
    Go To  ${HOME_URL}?year_from=2026&year_to=2026
    ${page}=  Get Text  body
    Should Contain  ${page}  Book 1
    Should Not Contain  ${page}  Article 1
    Should Contain  ${page}  Current references count: 1

Moving The Year Slider Updates The List
    Fill Text  id=year-to  2025
    Get Url  *=  year_to=2025
    ${page}=  Get Text  body
    Should Contain  ${page}  Article 1
    Should Not Contain  ${page}  Book 1
    Should Contain  ${page}  Current references count: 1

*** Keywords ***
Create Searchable References
    Reset Database
    Go To New Reference Page
    Fill In Reference Form  test1  Book 1  Author 1  2026  test
    Submit Reference
    Create Article Reference  test2  Article 1  Author 2  2025  test  1  1
    Go To Starting Page

Search For
    [Arguments]  ${term}
    Fill Text  id=search  ${term}
    Click  text="Search"
