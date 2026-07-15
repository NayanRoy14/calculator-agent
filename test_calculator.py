from calculator import Calculator

def run_tests():
    calc = Calculator()
    print('Testing Add: ', calc.add(2, 3) == 5)
    print('Testing Subtract: ', calc.subtract(5, 3) == 2)
    print('Testing Multiply: ', calc.multiply(2, 3) == 6)  # Should fail!
    try:
        calc.divide(5, 0)
        print('Testing Divide Error: False')
    except ValueError:
        print('Testing Divide Error: True')

if __name__ == '__main__':
    run_tests()
