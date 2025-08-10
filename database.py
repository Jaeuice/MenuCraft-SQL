#!/usr/bin/env python3
import psycopg2

#####################################################
##  Database Connection
#####################################################

'''
Connect to the database using the connection string
'''
def openConnection():
    # connection parameters - ENTER YOUR LOGIN AND PASSWORD HERE
    userid = ""
    passwd = ""
    myHost = ""

    # Create a connection to the database
    conn = None
    try:
        # Parses the config file and connects using the connect string
        conn = psycopg2.connect(database=userid,
                                    user=userid,
                                    password=passwd,
                                    host=myHost)
    except psycopg2.Error as sqle:
        print("psycopg2.Error : " + sqle.pgerror)
    
    # return the connection to use
    return conn

'''
Validate staff based on username and password
'''
def checkStaffLogin(staffID, password):
    with openConnection() as conn:
        with conn.cursor() as curs:
            curs.execute("SELECT Password FROM Staff WHERE StaffID = %s", (staffID,))
            result = curs.fetchone()
            if result is None:
                print("No such user found.")
                return None
            if result[0] == password:
                curs.execute("SELECT * FROM Staff WHERE StaffID = %s", (staffID,))
                print("Login successful.")
                user_info = curs.fetchall()
                if user_info:
                    return user_info[0] 
                return None 
            else:
                print("Password does not match.")
                return None


'''
List all the associated menu items in the database by staff
'''
def findMenuItemsByStaff(staffID):
    conn = openConnection()
    if conn is None:
        return None

    try:
        with conn.cursor() as curs:
            query = """
                SELECT 
                mi.MenuItemID,
                mi.Name,
                mi.Description,
                COALESCE(NULLIF(CONCAT_WS('|', NULLIF(c1.CategoryName, ''), NULLIF(c2.CategoryName, ''), NULLIF(c3.CategoryName, '')), ''), '') AS CombinedCategories,
                COALESCE(NULLIF(CONCAT_WS('-', NULLIF(ct.CoffeeTypeName, ''), NULLIF(mk.MilkKindName, '')), ''), '') AS CombinedOptions,
                mi.Price,
                TO_CHAR(mi.ReviewDate, 'DD-MM-YYYY') AS FormattedReviewDate,
                CONCAT(s.FirstName, ' ', s.LastName) AS Reviewer,
                s.StaffID
            FROM MenuItem mi
            LEFT JOIN Staff s ON mi.Reviewer = s.StaffID
            LEFT JOIN Category c1 ON mi.CategoryOne = c1.CategoryID
            LEFT JOIN Category c2 ON mi.CategoryTwo = c2.CategoryID
            LEFT JOIN Category c3 ON mi.CategoryThree = c3.CategoryID
            LEFT JOIN CoffeeType ct ON mi.CoffeeType = ct.CoffeeTypeID
            LEFT JOIN MilkKind mk ON mi.MilkKind = mk.MilkKindID
            WHERE s.StaffID = %s
            ORDER BY
                mi.ReviewDate ASC, 
                (CASE WHEN mi.Description IS NULL THEN 0 ELSE 1 END) ASC, 
                mi.Description ASC,  
                mi.Price DESC;  
            """

            curs.execute(query, (staffID,))
            results = curs.fetchall()
            curs.close()
            conn.close()
            if not results:
                return []

            new_list = []
            for result in results:
                if len(result) >= 9: 
                    new_list.append({
                        'menuitem_id': result[0],
                        'name': result[1],
                        'description': result[2] if result[2] is not None else '',
                        'category': result[3],
                        'coffeeoption': result[4],
                        'price': result[5],
                        'reviewdate': result[6],
                        'reviewer': result[7],
                        'staff_id': result[8]
                    })
                else:
                    print("Unexpected result length:", len(result))
            return new_list
        
    except psycopg2.Error as sqle:
        print("psycopg2.Error : " + sqle.pgerror)
        return []

    finally:
        if conn:
            conn.close() 

'''
Find a list of menu items based on the searchString provided as parameter
See assignment description for search specification
'''
def findMenuItemsByCriteria(searchString):
    conn = openConnection()
    if conn is None:
        return None
    
    try:
        with conn.cursor() as curs:

            query = """
                SELECT 
                mi.MenuItemID,
                mi.Name,
                mi.Description,
                COALESCE(NULLIF(CONCAT_WS('|', NULLIF(c1.CategoryName, ''), NULLIF(c2.CategoryName, ''), NULLIF(c3.CategoryName, '')), ''), '') AS CombinedCategories,
                COALESCE(NULLIF(CONCAT_WS('-', NULLIF(ct.CoffeeTypeName, ''), NULLIF(mk.MilkKindName, '')), ''), '') AS CombinedOptions,
                mi.Price,
                TO_CHAR(mi.ReviewDate, 'DD-MM-YYYY') AS FormattedReviewDate,
                CONCAT(s.FirstName, ' ', s.LastName) AS Reviewer
            FROM MenuItem mi
            LEFT JOIN Staff s ON mi.Reviewer = s.StaffID
            LEFT JOIN Category c1 ON mi.CategoryOne = c1.CategoryID
            LEFT JOIN Category c2 ON mi.CategoryTwo = c2.CategoryID
            LEFT JOIN Category c3 ON mi.CategoryThree = c3.CategoryID
            LEFT JOIN CoffeeType ct ON mi.CoffeeType = ct.CoffeeTypeID
            LEFT JOIN MilkKind mk ON mi.MilkKind = mk.MilkKindID
            WHERE 
                (mi.ReviewDate IS NULL OR mi.ReviewDate >= (CURRENT_DATE - INTERVAL '10 years')) AND
                (
                   LOWER(mi.Name) LIKE LOWER(%s) OR
                   LOWER(mi.Description) LIKE LOWER(%s) OR
                   LOWER(c1.CategoryName) LIKE LOWER(%s) OR
                   LOWER(c2.CategoryName) LIKE LOWER(%s) OR
                   LOWER(c3.CategoryName) LIKE LOWER(%s) OR
                   LOWER(ct.CoffeeTypeName) LIKE LOWER(%s) OR
                   LOWER(mk.MilkKindName) LIKE LOWER(%s) OR
                   LOWER(COALESCE(CONCAT(s.FirstName, ' ', s.LastName), '')) LIKE LOWER(%s)
                )
            ORDER BY
                (s.StaffID IS NULL) DESC,
                mi.ReviewDate DESC;
            """
            pattern = f'%{searchString}%'
            curs.execute(query, ( pattern, pattern, pattern, pattern, pattern, pattern, pattern, pattern))
            results = curs.fetchall()
            curs.close()
            conn.close()

            new_list = []
            for result in results:
                new_list.append({
                    'menuitem_id': result[0],
                    'name': result[1],
                    'description': result[2] if result[2] is not None else '',
                    'category': result[3],
                    'coffeeoption': result[4],
                    'price': result[5],
                    'reviewdate': result[6]  if result[6] is not None else '',
                    'reviewer': result[7]  if result[7] is not None else '',
                })
            return new_list
    except psycopg2.Error as sqle:
        print("psycopg2.Error : " + sqle.pgerror)
        return []

    finally:
        if conn:
            conn.close()


def addMenuItem(name, description, categoryone, categorytwo, categorythree, coffeetype, milkkind, price):
    conn = openConnection()
    if conn is None:
        return False

    try:
        with conn.cursor() as curs:

            def get_id(query, value):
                if value and value.strip():
                    curs.execute(query, (value.strip().lower(),))
                    result = curs.fetchone()
                    return result[0] if result else None
                return None

            category_one_id = get_id("SELECT CategoryID FROM Category WHERE LOWER(CategoryName) = LOWER(%s)", categoryone)
            category_two_id = get_id("SELECT CategoryID FROM Category WHERE LOWER(CategoryName) = LOWER(%s)", categorytwo)
            category_three_id = get_id("SELECT CategoryID FROM Category WHERE LOWER(CategoryName) = LOWER(%s)", categorythree)
            coffee_type_id = get_id("SELECT CoffeeTypeID FROM CoffeeType WHERE LOWER(CoffeeTypeName) = LOWER(%s)", coffeetype)
            milk_kind_id = get_id("SELECT MilkKindID FROM MilkKind WHERE LOWER(MilkKindName) = LOWER(%s)", milkkind)

            curs.callproc('add_menu_item', [name, description, category_one_id, category_two_id, category_three_id, coffee_type_id, milk_kind_id, price])
            result = curs.fetchone()
            if result and result[0]:
                conn.commit()
            return result[0] if result else False
    except psycopg2.Error as e:
        return False
    finally:
        if conn:
            conn.close()

'''
Update an existing menu item
'''

def updateMenuItem(menu_item_id, name, description, categoryone, categorytwo, categorythree, coffeetype, milkkind, price, reviewdate, reviewer):
    print("Starting to update menu item...")
    conn = openConnection()
    if conn is None:
        return False

    try:
        with conn.cursor() as curs:
            def get_id(query, value):
                if value and value.strip():
                    curs.execute(query, (value.strip().lower(),))
                    result = curs.fetchone()
                    return result[0] if result else None
                return None

            category_one_id = get_id("SELECT CategoryID FROM Category WHERE LOWER(CategoryName) = LOWER(%s)", categoryone)
            category_two_id = get_id("SELECT CategoryID FROM Category WHERE LOWER(CategoryName) = LOWER(%s)", categorytwo)
            category_three_id = get_id("SELECT CategoryID FROM Category WHERE LOWER(CategoryName) = LOWER(%s)", categorythree)
            coffee_type_id = get_id("SELECT CoffeeTypeID FROM CoffeeType WHERE LOWER(CoffeeTypeName) = LOWER(%s)", coffeetype)
            milk_kind_id = get_id("SELECT MilkKindID FROM MilkKind WHERE LOWER(MilkKindName) = LOWER(%s)", milkkind)
            
            reviewer = reviewer.strip() if reviewer and reviewer.strip() else None
            curs.callproc("update_menu_item", [menu_item_id, name, description, category_one_id, category_two_id, category_three_id, coffee_type_id, milk_kind_id, price, reviewdate, reviewer])
            conn.commit()
            return True

    except psycopg2.Error as e:
        return False

    finally:
        if conn:
            conn.close()
