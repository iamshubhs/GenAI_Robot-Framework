*** Settings ***
Library    SeleniumLibrary        screenshot_root_directory: ExecutionScreenshot
Library    JSONLibrary

Suite Setup    Open Browser To Login
Suite Teardown    Close Browser

*** Variables ***
${BROWSER}    Chrome
${URL}        https://opensource-demo.orangehrmlive.com/web/index.php/auth/login

*** Keywords ***
Open Browser To Login
    Open Browser    ${URL}    ${BROWSER}
    Maximize Browser Window
    Wait Until Page Contains Element    xpath://*[@name="username"]

Login With Credentials
    Input Text    //*[@name="username"]    Admin
    Input Text    //*[@name="password"]    admin123
    Click Element    //button[contains(@class,"login-button")]


Verify Login Success
    Wait Until Page Contains Element    xpath://*[@class="oxd-sidepanel"]          timeout=5 seconds

*** Test Cases ***
Login Test With Healing
    Login With Credentials
    Verify Login Success
