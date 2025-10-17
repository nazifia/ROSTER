import openpyxl

wb = openpyxl.load_workbook('test_download.xlsx')
print(f'Sheets: {wb.sheetnames}')

for sheet_name in wb.sheetnames:
    sheet = wb[sheet_name]
    print(f'\n{sheet_name} sheet:')
    print(f'  Max row: {sheet.max_row}')
    print(f'  Max column: {sheet.max_column}')
    if 'A1' in [cell.coordinate for cell in sheet['A']]:
        print(f'  A1: {sheet["A1"].value}')
    if 'B1' in [cell.coordinate for cell in sheet['B']]:
        print(f'  B1: {sheet["B1"].value}')

print('\nExcel file is valid!')

