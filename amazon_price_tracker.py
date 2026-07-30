"""
https://www.amazon.com/Lenovo-ThinkPad-P52-i7-8850H-Windows/dp/B0BYKQ45NP
"""

#import
import requests
import sys
import time
import threading
import yagmail
from pathlib import Path
from bs4 import BeautifulSoup
from PyQt6.QtWidgets import QApplication, QMainWindow, QDialog, QLabel, QLineEdit, QPushButton, QTreeWidget, QTreeWidgetItem, QScrollBar, QHeaderView
from PyQt6 import uic
from PyQt6.QtCore import Qt, QSize, QRect
from PyQt6.QtGui import QFontMetrics
from email_validator import validate_email, EmailNotValidError, EmailUndeliverableError

headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/148.0.0.0 Safari/537.36 OPR/132.0.0.0",
    "Accept-Language": "en-US,en;q=0.9",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8"
}

class EditItem(QDialog):
    def __init__(self):
        super().__init__()

        file_folder = Path(__file__).parent
        ui_file_path = file_folder / "edit_item_ui.ui"

        uic.loadUi(ui_file_path, self)

        self.error_label = self.findChild(QLabel, "label_2")

        self.edit_name = self.findChild(QLineEdit, "lineEdit")
        self.edit_url = self.findChild(QLineEdit, "lineEdit_2")
        self.edit_target = self.findChild(QLineEdit, "lineEdit_3")
        self.edit_email = self.findChild(QLineEdit, "lineEdit_4")

        self.update_button = self.findChild(QPushButton, "pushButton_2")
        self.cancel_button = self.findChild(QPushButton, "pushButton")

        self.edit_name.setPlaceholderText("Name (full name will still be product name):")
        self.edit_url.setPlaceholderText("URL:")
        self.edit_target.setPlaceholderText("Target Price:")
        self.edit_email.setPlaceholderText("Email:")

        self.update_button.clicked.connect(lambda checked = False: self.return_updated())
        self.cancel_button.clicked.connect(self.close)

        self.setWindowTitle("Edit")

    def return_updated(self):
        new_name = self.edit_name.text()
        new_url = self.edit_url.text()
        new_target = self.edit_target.text()
        new_email = self.edit_email.text()

        check_url = self.check_url(new_url)

        if check_url[0] and self.check_email(new_email) and self.check_target(new_target):
            new_product_name = check_url[1]
            new_product_price = check_url[2]
            
            self.updated_list = [new_name, new_url, new_target, new_email, new_product_name, new_product_price]

            self.done(1)

    def check_url(self, url):
        if url == "": 
            return (True, None, None)
        
        session = requests.Session()

        for i in range(5): 
            try:
                page = session.get(url, headers = headers, timeout = 10) #try to retrieve page
            except (requests.exceptions.MissingSchema, requests.exceptions.InvalidSchema): #if url invalid
                self.error_label.setText("Invalid URL.")
                return (False,)
            except requests.exceptions.RequestException: #if network problem
                self.error_label.setText("Could not reach page.")
                return (False,)

            if page.status_code == 200 and "captcha" not in page.text.lower(): #code 200 = sucessful request, make sure no captcha
                break

            self.error_label.setText(f"Blocked, retrying ({i + 1}/5)...") 
            QApplication.processEvents()
            time.sleep(2)

        else: 
            self.error_label.setText("Blocked, try again later.")
            return (False,)

        if page.status_code != 200:
            self.error_label.setText(f"failed to retrieve page, status code: {page.status_code}")
            return (False,)
        
        soup = BeautifulSoup(page.content, "html.parser")

        title = soup.find(id = "productTitle") 

        price_whole = soup.find("span", class_ = "a-price-whole") 
        price_fraction = soup.find("span", class_ = "a-price-fraction")

        
        if price_whole and price_fraction: 
            product = title.getText().strip() #remove excess spaces in front of title
            price = "$" + str(float((f"{price_whole.getText()}{price_fraction.getText()}").replace(",", ""))) 
            #combined price as string

            tracked_list = QApplication.instance().tracked_list

            if len(tracked_list.findItems(product, Qt.MatchFlag.MatchExactly)) > 0: # if product is not yet in list
                self.error_label.setText("Already tracking.")

            else:
                return (True, product, price)
        else:
            self.error_label.setText("Could not find price.")
            return (False,)
    
    def check_email(self, email):
        if email == "":
            return True
        
        try:
            email_valid = validate_email(email, check_deliverability = True)
            return True

        except EmailNotValidError as e:
            self.error_label.setText("Invalid email.")
            return False 
                
        except EmailUndeliverableError: 
            self.error_label.setText("Email cannot receive emails.")
            return False 

    def check_target(self, target):
        if target == "":
            return True
        
        try:
            target = float(target)
            return True
        except TypeError:
            self.error_label.setText("Invalid target price.")
            return False

"---------------------------------------------APP--------------------------------------------"

class App(QMainWindow): #app class
    def __init__(self):
        super().__init__()

        file_folder = Path(__file__).parent

        ui_file_path = file_folder / "tracker_ui.ui"

        uic.loadUi(ui_file_path, self) #load ui from .ui file

        self.setWindowTitle("Amazon Price Tracker")

        self.url_entry = self.findChild(QLineEdit, "lineEdit")
        self.target_price_entry = self.findChild(QLineEdit, "lineEdit_2")
        self.email_entry = self.findChild(QLineEdit, "lineEdit_3")
        self.url_button = self.findChild(QPushButton, "pushButton")


        self.tracked_list = self.findChild(QTreeWidget, "treeWidget")
        self.scrollbar = self.findChild(QScrollBar, "verticalScrollBar")

        self.error_label = self.findChild(QLabel, "label")

        self.tracked_list.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOn) #turn vertical scrollbar always on
        self.tracked_list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff) #keep horizontal scrollbar always off
        self.tracked_list.setTextElideMode(Qt.TextElideMode.ElideRight) #truncate if string is too long
        self.tracked_list.setHeaderHidden(True) #no header
        self.tracked_list.setWordWrap(True) #words wrap to next line
        self.tracked_list.setUniformRowHeights(False)

        QApplication.instance().tracked_list = self.tracked_list #this makes the widget accessible from anywhere (later used in EditItem())

        self.url_button.clicked.connect(self.get_price)
        self.url_entry.setPlaceholderText("URL:")
        self.target_price_entry.setPlaceholderText("Target Price:")
        self.email_entry.setPlaceholderText("Email (leave empty for no email):")

        self.error_label.setAlignment(Qt.AlignmentFlag.AlignCenter) #align text in label to center

        self.add_item("Dhruva", "$15", 10, "Not_URL", "")

        self.check_prices()

        
    def calculate_tree_height(self, string, max_width, add_text): #calculate the height needed for an item to contain some text
        metrics = QFontMetrics(self.error_label.font())
        flags = Qt.TextFlag.TextWordWrap | Qt.AlignmentFlag.AlignTop | Qt.TextFlag.TextWrapAnywhere #allow word wrapping for better estimate
        text_rect = metrics.boundingRect(QRect(0, 0, max_width, 99999), flags, add_text + string) #returns estimate of the rectangular
        return text_rect.height() + 24 #return height of rect + some padding                       area that the widget will take up
    

    def check_email(self, email):
        try:
            email_valid = validate_email(email, check_deliverability = True)
            return True

        except EmailNotValidError as e:
            print("Error:", e)
            return False
                
        except EmailUndeliverableError:
            print("Error", e)
            return False
        

    def edit_item(self, item):
        while item.parent() != None: #loop to highest parent
            item = item.parent()

        dialog = EditItem()

        if dialog.exec():
            updated_items = dialog.updated_list
            print(updated_items)

            new_name = updated_items[0]
            new_url = updated_items[1]
            new_target = updated_items[2]
            new_email = updated_items[3] 
            new_product_name = updated_items[4]
            new_product_price = updated_items[5]

            cleaned_url = new_url.split("?")[0].split("/ref=")[0]
            #0 = current price, 1 = target price, 2 = full name, 3 = URL, 4 = email, 5+ = buttons
        
            item_width = self.tracked_list.columnWidth(0)  #width of treeWidget
            indent_width = self.tracked_list.indentation() #indent width
            max_width = item_width - indent_width #px width of the child    

            if new_name:
                item.setText(0, new_name)

            if new_url:
                url_height = self.calculate_tree_height(cleaned_url, max_width, "URL: ") #recalculate height needed based on updated str
                name_height = self.calculate_tree_height(new_product_name, max_width, "Full Name: ")

                item.child(3).setSizeHint(0, QSize(10, url_height))
                item.child(3).setText(0, f"URL: {cleaned_url}")

                item.child(2).setSizeHint(0, QSize(10, name_height))
                item.child(2).setText(0, f"Full Name: {new_product_name}")

                item.child(0).setText(0, f"Current Price: {new_product_price}")

            if new_target:
                item.child(1).setText(0, f"Target Price ${new_target:.2f}")

            if new_email:
                email_height = self.calculate_tree_height(self.email_entry.text(), max_width, "Email Recipient: ")

                item.child(4).setSizeHint(0, QSize(10, email_height))
                item.child(4).setText(0, f"Email Recipient: {new_email}")

            #replace buttons so they fit in their new slots
            edit = item.child(5) 
            delete = item.child(6)
            more_info = item.child(7)

            edit_button = QPushButton("Edit")
            delete_button = QPushButton("Delete")
            more_info_button = QPushButton("More info")

            edit_button.clicked.connect(lambda checked = False, b = edit: self.edit_item(b)) 
            delete_button.clicked.connect(lambda checked = False, b = edit: self.delete_item(b))

            self.tracked_list.setItemWidget(edit, 0, edit_button)
            self.tracked_list.setItemWidget(delete, 0, delete_button)
            self.tracked_list.setItemWidget(more_info, 0, more_info_button)


    def delete_item(self, item):
        while item.parent() != None:
            item = item.parent()

        item_index = self.tracked_list.indexOfTopLevelItem(item)
        self.tracked_list.takeTopLevelItem(item_index)


    def get_price(self):
        self.error_label.setText("Working...")
        QApplication.processEvents() #make pyqt process the setText()
    
        url = self.url_entry.text() 
        target_price = self.target_price_entry.text()

        try:
            target_price = float(target_price)
        except ValueError:
            self.error_label.setText("Invalid Target Price.") 
            
        session = requests.Session()

        for i in range(5): 
            try:
                page = session.get(url, headers = headers, timeout = 10) #try to retrieve page
            except (requests.exceptions.MissingSchema, requests.exceptions.InvalidSchema): #if url invalid
                self.error_label.setText("Invalid URL.")
                return None
            except requests.exceptions.RequestException: #if network problem
                self.error_label.setText("Could not reach page.")
                return None

            if page.status_code == 200 and "captcha" not in page.text.lower(): #if works
                break

            self.error_label.setText(f"Blocked, retrying ({i + 1}/5)...") #waits 2 seconds and tries again if blocked by amazon
            QApplication.processEvents()
            time.sleep(2)

        else: #if 5 times and no work, blocked
            self.error_label.setText("Blocked, try again later.")
            return None

        if page.status_code != 200: #if failed to get for some reason
            self.error_label.setText(f"failed to retrieve page, status code: {page.status_code}")
            return None

        soup = BeautifulSoup(page.content, "html.parser")

        title = soup.find(id = "productTitle") 

        price_whole = soup.find("span", class_ = "a-price-whole")
        price_fraction = soup.find("span", class_ = "a-price-fraction")

        if price_whole and price_fraction: 
            product = title.getText().strip() #remove excess spaces in front of title
            price = "$" + str(float((f"{price_whole.getText()}{price_fraction.getText()}").replace(",", ""))) 
            #combined price as string

            if len(self.tracked_list.findItems(product, Qt.MatchFlag.MatchExactly)) > 0: # if product is not yet in list
                self.error_label.setText("Already tracking.")
            else:
                cleaned_url = url.split("?")[0].split("/ref=")[0]

                user_email = self.email_entry.text()

                email_valid = self.check_email(user_email)

                if user_email == "":
                    user_email = "None"
                
                if email_valid or user_email == "None":

                    self.add_item(product, price, target_price, cleaned_url, user_email)
                   
                else:
                    self.error_label.setText("Invalid email.")
                    return None
        else:
            self.error_label.setText("Could not retrieve price.")
            
        return None
    
    
    def add_item(self, product, price, target_price, cleaned_url, user_email):

        item_width = self.tracked_list.columnWidth(0)  #width of treeWidget
        indent_width = self.tracked_list.indentation() #indent width
        max_width = item_width - indent_width #px width of the child    

        name_height = self.calculate_tree_height(product, max_width, "Full Name: ")
        url_height = self.calculate_tree_height(cleaned_url, max_width, "URL: ")
        email_height = self.calculate_tree_height(self.email_entry.text(), max_width, "Email Recipient: ")

        thing = QTreeWidgetItem(self.tracked_list, [product])

        QTreeWidgetItem(thing, [f"Current Price: {price}"])
        QTreeWidgetItem(thing, [f"Target Price: ${target_price:.2f}"])
        full_name = QTreeWidgetItem(thing, [f"Full Name: {product}"])
        url_item = QTreeWidgetItem(thing, [f"URL: {cleaned_url}"])
        email = QTreeWidgetItem(thing, [f"Email Recipient: {user_email}"])

        edit = QTreeWidgetItem(thing)
        delete = QTreeWidgetItem(thing)
        more_info = QTreeWidgetItem(thing)

        full_name.setSizeHint(0, QSize(10, name_height))
        url_item.setSizeHint(0, QSize(10, url_height))
        email.setSizeHint(0, QSize(10, email_height))

        edit_button = QPushButton("Edit")
        delete_button = QPushButton("Delete")
        more_info_button = QPushButton("More info")

        edit_button.clicked.connect(lambda checked = False, b = edit: self.edit_item(b)) 
        delete_button.clicked.connect(lambda checked = False, b = edit: self.delete_item(b))

        self.tracked_list.setItemWidget(edit, 0, edit_button)
        self.tracked_list.setItemWidget(delete, 0, delete_button)
        self.tracked_list.setItemWidget(more_info, 0, more_info_button)

        self.error_label.setText("Finished!")
            
        return None
    
    
    def check_prices(self): #check and refresh prices
        for i in range(self.tracked_list.topLevelItemCount()): #iterate through parents of treewidget
            item = self.tracked_list.topLevelItem(i)
            info = []
            
            for j in range(item.childCount()): #for each parent, iterate through its children
                info.append(item.child(j).text(0))

            usuable_info = []
            for k in range(5): #first 5 children for info, since last 3 are buttons
                usuable_info.append(info[k].split(": ")[1]) #split based on ": " and get the second half the get info

            url = usuable_info[3] 
            target_price = float(usuable_info[1][1:])
            product_name = usuable_info[2]
            user_email = usuable_info[4]

            session = requests.Session()

            for _ in range(5): 
                try:
                    page = session.get(url, headers = headers, timeout = 10) 
                except (requests.exceptions.MissingSchema, requests.exceptions.InvalidSchema): #if url invalid
                    return None
                except requests.exceptions.RequestException: #if network problem
                    return None

                if page.status_code == 200 and "captcha" not in page.text.lower(): #if works
                    break

                time.sleep(2)

            else: 
                return None
            
            if page.status_code != 200: #if failed to get for some reason
                return None

            soup = BeautifulSoup(page.content, "html.parser")

            price_whole = soup.find("span", class_ = "a-price-whole") 
            price_fraction = soup.find("span", class_ = "a-price-fraction")

            if price_whole and price_fraction:
                current_price = float((f"{price_whole.getText()}{price_fraction.getText()}").replace(",", ""))

            else:
                self.error_label.setText("Refresh Error: Failed to retrieve price.")
                return None

            if current_price < target_price: 
                if user_email != "None":
                    print(user_email)
                    
                    yag = yagmail.Client("alexshawetp@gmail.com", "xtqi ubqc drpb colh") #log into gmail sender

                    to = user_email
                    subject = "Amazon Price Tracker"
                    body = f'''Hello! Your tracked Amazon product {product_name} is under your target price at ${float(current_price):.2f}.
                    URL: {url}'''
                    
                    try: 
                        yag.send(to, subject, contents = body) 
                    except Exception as e:
                        print(f"Error: {e}")

        threading.Timer(15, self.check_prices).start() #run function every 15 seconds (change longer when ship)
        

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = App()
    window.show()
    sys.exit(app.exec())


#---------------END---------------