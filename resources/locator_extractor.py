from selenium import webdriver
from selenium.webdriver.common.by import By
import json
import time

def capture_locators(url="https://opensource-demo.orangehrmlive.com/web/index.php/auth/login", browser="chrome"):
    if browser.lower() == "chrome":
        driver = webdriver.Chrome()
    elif browser.lower() == "firefox":
        driver = webdriver.Firefox()
    else:
        raise Exception("Browser not supported")

    driver.get(url)
    time.sleep(3)

    locators = []

    # Example: capture inputs, buttons, links
    elements = driver.find_elements(By.XPATH, "//*[@id or @name or @class]")
    for el in elements:
        try:
            tag = el.tag_name
            attrs = {
                "id": el.get_attribute("id"),
                "name": el.get_attribute("name"),
                "class": el.get_attribute("class"),
                "placeholder": el.get_attribute("placeholder"),
                "text": el.text.strip()
            }
            xpath = driver.execute_script(
                "function absoluteXPath(element) {"
                "var comp, comps = [];"
                "var parent = null;"
                "var xpath = '';"
                "var getPos = function(element) {"
                "var position = 1, curNode;"
                "if (element.nodeType == Node.ATTRIBUTE_NODE) return null;"
                "for (curNode = element.previousSibling; curNode; curNode = curNode.previousSibling){"
                "if (curNode.nodeName == element.nodeName) position++;}"
                "return position;};"

                "if (element instanceof Document) return '/';"

                "for (; element && !(element instanceof Document); element = element.nodeType ==Node.ATTRIBUTE_NODE ? element.ownerElement : element.parentNode) {"
                "comp = comps[comps.length] = {};"
                "switch (element.nodeType) {"
                "case Node.TEXT_NODE:"
                "comp.name = 'text()';"
                "break;"
                "case Node.ATTRIBUTE_NODE:"
                "comp.name = '@' + element.nodeName;"
                "break;"
                "case Node.PROCESSING_INSTRUCTION_NODE:"
                "comp.name = 'processing-instruction()';"
                "break;"
                "case Node.COMMENT_NODE:"
                "comp.name = 'comment()';"
                "break;"
                "case Node.ELEMENT_NODE:"
                "comp.name = element.nodeName;"
                "break;"
                "}"
                "comp.position = getPos(element);"
                "}"
                "for (var i = comps.length-1; i >= 0; i--) {"
                "comp = comps[i];"
                "xpath += '/' + comp.name.toLowerCase();"
                "if (comp.position !== null) xpath += '[' + comp.position + ']';"
                "}"
                "return xpath;"
                "} return absoluteXPath(arguments[0]);", el)

            locators.append({"tag": tag, "attributes": attrs, "xpath": xpath})

        except Exception:
            continue

    driver.quit()

    # Save locators to JSON
    with open("locators.json", "w", encoding="utf-8") as f:
        json.dump(locators, f, indent=4)

    print(f"✅ Captured {len(locators)} locators. Saved to locators.json")

if __name__ == "__main__":
    capture_locators()
