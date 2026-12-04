def xor(a, b):
    """Perform XOR operation on two binary strings"""
    result = []
    # Start from index 1 because the first bit always becomes 0 after XOR
    for i in range(1, len(b)):
        if a[i] == b[i]:
            result.append('0')
        else:
            result.append('1')
    return ''.join(result)

def mod2div(dividend, divisor):
    """Modulo-2 binary division to find the remainder"""
    pick = len(divisor)
    # Slice the dividend to match the length of the divisor
    tmp = dividend[0:pick]

    print("-" * 45)
    print("Starting division steps (XOR):")

    while pick < len(dividend):
        if tmp[0] == '1':
            # If the leftmost bit is 1, XOR with the divisor
            print(f"  {tmp} XOR {divisor}  --> ", end="")
            tmp = xor(divisor, tmp) + dividend[pick]
        else:
            # If the leftmost bit is 0, XOR with all zeros
            print(f"  {tmp} XOR {'0'*pick}  --> ", end="")
            tmp = xor('0'*pick, tmp) + dividend[pick]

        print(f"{tmp} (bit '{dividend[pick]}' brought down)")
        pick += 1

    # Final step when there are no more bits to bring down
    if tmp[0] == '1':
        print(f"  {tmp} XOR {divisor}  --> ", end="")
        tmp = xor(divisor, tmp)
    else:
        print(f"  {tmp} XOR {'0'*len(divisor)}  --> ", end="")
        tmp = xor('0'*len(divisor), tmp)

    print(f"{tmp}")
    print("-" * 45)
    return tmp

def calculate_crc(data, generator):
    """Main function to prepare data and calculate CRC"""
    print(f"Original Data (D): {data}")
    print(f"Generator: {generator}")

    r = len(generator) - 1
    print(f"Number of appended zeros (r): {r}")

    # Append r zeros to the end of the data
    appended_data = data + '0' * r
    print(f"Shifted Data: {appended_data}")

    # Calculate remainder
    remainder = mod2div(appended_data, generator)

    # Combine original data and remainder for transmission
    codeword = data + remainder

    print(f"Final Remainder (CRC / R): {remainder}")
    print(f"Transmitted Codeword <D, R>: {codeword}")
    return codeword

# --- Run the code with the example ---
data_input = "10111001"
generator_input = "1101"

calculate_crc(data_input, generator_input)
