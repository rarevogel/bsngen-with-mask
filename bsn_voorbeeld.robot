*** Settings ***
Documentation     Voorbeelden van BsnLibrary: test-BSN's genereren en controleren.
Library           BsnLibrary.py    seed=42
Library           Collections

*** Variables ***
${MASKER}         80000????


*** Test Cases ***
Genereer Een Test-BSN
    ${bsn}=    Genereer Bsn    ${MASKER}
    Log    Test-BSN: ${bsn}
    Bsn Moet Geldig Zijn    ${bsn}
    Bsn Moet Voldoen Aan Masker    ${bsn}    ${MASKER}

Genereer Meerdere Unieke BSN's
    @{bsns}=    Genereer Bsns    ${MASKER}    aantal=5
    Length Should Be    ${bsns}    5
    List Should Not Contain Duplicates    ${bsns}
    FOR    ${bsn}    IN    @{bsns}
        Bsn Moet Geldig Zijn    ${bsn}
    END

Aantal Mogelijke BSN's Voor Masker
    ${n}=    Aantal Bsns    ${MASKER}
    Should Be Equal As Integers    ${n}    909

Oud BSN Zonder Voorloopnul Is Geldig
    Bsn Moet Geldig Zijn    10000021
    ${b}=    Normaliseer Bsn    10000021
    Should Be Equal    ${b}    010000021

Ongeldig BSN Wordt Herkend
    Bsn Moet Ongeldig Zijn    123456789
    ${ok}=    Is Geldig Bsn    123456789
    Should Not Be True    ${ok}

Negatieve Test Met Gegenereerd Ongeldig Nummer
    ${fout}=    Genereer Ongeldig Bsn    ${MASKER}
    Bsn Moet Ongeldig Zijn    ${fout}
    Bsn Moet Voldoen Aan Masker    ${fout}    ${MASKER}

Uitwerking In Het Log
    ${tekst}=    Uitwerking Elfproef    123456789
    Should Contain    ${tekst}    ONGELDIG
