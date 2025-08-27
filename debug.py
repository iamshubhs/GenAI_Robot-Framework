import xml.etree.ElementTree as ET
from groq import Groq
import re
import subprocess
import os
import shutil

# Configuration
GROQ_API_KEY = "not-xxxx"
ROBOT_FILE = "tests/testcase.robot"
OUTPUT_XML = "output.xml"

class SimpleRobotDebugger:
    def __init__(self):
        self.client = Groq(api_key=GROQ_API_KEY)
        
    def read_output_xml(self):
        """Read all failure messages from output.xml"""
        if not os.path.exists(OUTPUT_XML):
            return "No output.xml file found"
        
        try:
            with open(OUTPUT_XML, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Extract failure messages using simple text search
            lines = content.split('\n')
            error_lines = []
            
            for line in lines:
                # Look for common error patterns
                if any(keyword in line.lower() for keyword in [
                    'fail', 'error', 'exception', 'timeout', 'not found',
                    'unable to locate', 'no such element', 'click intercepted',
                    'stale element', 'no keyword with name'
                ]):
                    # Clean up XML tags
                    clean_line = re.sub(r'<[^>]+>', '', line).strip()
                    if clean_line and len(clean_line) > 10:
                        error_lines.append(clean_line)
            
            return '\n'.join(error_lines) if error_lines else "No errors found in output.xml"
            
        except Exception as e:
            return f"Error reading output.xml: {str(e)}"
    
    def get_robot_content(self):
        """Read robot file content"""
        try:
            with open(ROBOT_FILE, 'r', encoding='utf-8') as f:
                return f.read()
        except Exception as e:
            return f"Error reading robot file: {str(e)}"
    
    def analyze_with_ai(self, errors, robot_content):
        """Get AI suggestions for fixes"""
        prompt = f"""
You are a Robot Framework expert. Analyze these test failures and suggest exact fixes.

ERRORS FROM OUTPUT.XML:
{errors}

ROBOT FILE CONTENT:
{robot_content}

Rules:
1. Suggest EXACT line replacements
2. Keep Robot Framework syntax correct
3. Fix common issues: typos, locators, waits, imports
4. Output format must be:

FIXES:
OLD: exact line from robot file
NEW: corrected line
---
OLD: another line if needed
NEW: corrected line

Be precise - only suggest lines that exist in the robot file and need fixing.
"""
        
        try:
            response = self.client.chat.completions.create(
                model="llama-3.3-70b-versatile",
                messages=[{"role": "user", "content": prompt}],
                temperature=0.1
            )
            return response.choices[0].message.content
        except Exception as e:
            return f"AI analysis failed: {str(e)}"
    
    def extract_fixes(self, ai_response):
        """Extract OLD/NEW pairs from AI response"""
        fixes = []
        lines = ai_response.split('\n')
        
        old_line = None
        for line in lines:
            line = line.strip()
            if line.startswith('OLD:'):
                old_line = line[4:].strip()
            elif line.startswith('NEW:') and old_line:
                new_line = line[4:].strip()
                fixes.append((old_line, new_line))
                old_line = None
        
        return fixes
    
    def apply_fixes(self, fixes):
        """Apply fixes to robot file"""
        if not fixes:
            print("No fixes to apply")
            return False
        
        # Backup original file
        shutil.copy2(ROBOT_FILE, f"{ROBOT_FILE}.backup")
        
        try:
            with open(ROBOT_FILE, 'r', encoding='utf-8') as f:
                content = f.read()
            
            original_content = content
            applied_count = 0
            
            for old_line, new_line in fixes:
                if old_line in content:
                    print(f"Fixing: {old_line[:60]}... → {new_line[:60]}...")
                    content = content.replace(old_line, new_line)
                    applied_count += 1
                else:
                    print(f"Not found: {old_line[:60]}...")
            
            if applied_count > 0:
                with open(ROBOT_FILE, 'w', encoding='utf-8') as f:
                    f.write(content)
                print(f"\n🔧 Applied {applied_count}/{len(fixes)} fixes")
                return True
            else:
                print("No fixes could be applied")
                return False
                
        except Exception as e:
            print(f"Error applying fixes: {e}")
            # Restore backup
            if os.path.exists(f"{ROBOT_FILE}.backup"):
                shutil.copy2(f"{ROBOT_FILE}.backup", ROBOT_FILE)
            return False
    
    def run_robot_tests(self):
        """Run robot tests and return result"""
        cmd = ["robot", "--output", OUTPUT_XML, ROBOT_FILE]
        print(f"Running: {' '.join(cmd)}")
        
        result = subprocess.run(cmd, capture_output=True, text=True)
        print(result.stdout)
        
        if result.stderr:
            print(f"Errors: {result.stderr}")
        
        return result.returncode == 0
    
    def debug_cycle(self):
        """Main debugging cycle"""
        print("Reading test failures...")
        
        # Step 1: Read failures
        errors = self.read_output_xml()
        if "No errors found" in errors or not errors.strip():
            print("No failures found!")
            return True
        
        print(f"Found errors:\n{errors[:500]}...")
        
        # Step 2: Get robot file content
        robot_content = self.get_robot_content()
        
        # Step 3: AI analysis
        print("\n Analyzing with AI...")
        ai_response = self.analyze_with_ai(errors, robot_content)
        
        print(f" AI Suggestions:\n{ai_response}")
        
        
        # Step 6: Apply fixes
        # Step 4: Extract fixes
        fixes = self.extract_fixes(ai_response)
        if not fixes:
            print(" No fixes suggested")
            return False

        selected = self._select_fixes_interactively(fixes)
        if not selected:
            print("No fixes selected.")
            return False

        # Step 6: Apply only chosen fixes
        if self.apply_fixes(selected):
            print("\n Rerunning tests...")
            success = self.run_robot_tests()
            if success:
                print(" Tests are now passing!")
                return True
            else:
                print(" Tests still failing. Check the new failures.")
                choice = input("Restore backup? (y/n): ").lower()
                if choice == 'y':
                    shutil.copy2(f"{ROBOT_FILE}.backup", ROBOT_FILE)
                    print(" Backup restored")
                return False

        
        return False
    def _select_fixes_interactively(self, fixes):
        """
        Let the user choose which fixes to apply.
        Returns a filtered list of (OLD, NEW) pairs.
        """
        print(f"\nFound {len(fixes)} potential fixes:")
        for i, (old, new) in enumerate(fixes, 1):
            print(f"{i}. {old.strip()}  →  {new.strip()}")

        print("\nApply fixes:")
        print("  a = apply all")
        print("  s = select numbers (e.g., 1,3-5)")
        print("  r = random subset")
        print("  n = skip")
        choice = input("Choice: ").strip().lower()

        if choice == "a":
            return fixes
        if choice == "n":
            return []

        if choice == "s":
            raw = input("Enter fix numbers (comma/range, e.g., 1,3-4): ").strip()
            picks = set()
            for token in raw.split(","):
                token = token.strip()
                if "-" in token:
                    a, b = token.split("-", 1)
                    if a.isdigit() and b.isdigit():
                        for k in range(int(a), int(b) + 1):
                            picks.add(k)
                elif token.isdigit():
                    picks.add(int(token))
            return [fixes[i-1] for i in sorted(picks) if 1 <= i <= len(fixes)]

        if choice == "r":
            import random
            k = input(f"How many random fixes (1-{len(fixes)}): ").strip()
            try:
                k = max(1, min(int(k), len(fixes)))
            except:
                k = 1
            return random.sample(fixes, k)

        print("No valid choice. Skipping.")
        return []


def main():
    debugger = SimpleRobotDebugger()
    
    max_attempts = 3
    for attempt in range(1, max_attempts + 1):
        print(f"\n{'='*50}")
        print(f" Debug Attempt {attempt}/{max_attempts}")
        print(f"{'='*50}")
        
        if debugger.debug_cycle():
            print(" All tests are now passing!")
            break
        
        if attempt < max_attempts:
            choice = input(f"\nTry again? ({max_attempts - attempt} attempts left) (y/n): ").lower()
            if choice != 'y':
                break
    else:
        print(" Max attempts reached")



if __name__ == "__main__":
    main()