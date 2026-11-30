"""The 60-question bank: 20 questions for each of Easy, Medium and Hard.

Per level: Programming 4, Networks 3, OS 3, Architecture 2, DSA 3, DBMS 3, SQL 2.
Code blocks inside a question are fenced with triple backticks; the UI renders
them as preformatted code.
"""

LEVELS = ("easy", "medium", "hard")

PL = "Programming Languages and Fundamentals"
CN = "Computer Networks"
OS = "Operating Systems"
CA = "Computer Architecture and Organization"
DSA = "Data Structures and Algorithms"
DBMS = "Database Management Systems"
SQL = "SQL"

EXPECTED_DISTRIBUTION = {PL: 4, CN: 3, OS: 3, CA: 2, DSA: 3, DBMS: 3, SQL: 2}


def _q(level, subject, text, options, answer, explanation):
    """Build a question dict. `answer` is the 0-based index of the correct option."""
    assert len(options) == 4 and 0 <= answer <= 3
    return {
        "level": level,
        "subject": subject,
        "question_text": text,
        "option_a": options[0],
        "option_b": options[1],
        "option_c": options[2],
        "option_d": options[3],
        "correct_option": "ABCD"[answer],
        "explanation": explanation,
    }


EASY = [
    # ---- Programming Languages and Fundamentals (4)
    _q("easy", PL, "What is a variable in a program?",
       ["A fixed instruction executed directly by the CPU",
        "A named memory location that stores a value which can change during execution",
        "A file that contains the source code of a program",
        "A message the compiler prints when it finds an error"], 1,
       "A variable is a named storage location whose value can be read and modified while the program runs."),
    _q("easy", PL, "What is the main job of a compiler?",
       ["To run a program one statement at a time while interpreting it",
        "To manage memory and processes while a program is running",
        "To translate source code into machine code or another lower-level form",
        "To store the program's data on secondary storage"], 2,
       "A compiler translates a whole program written in a high-level language into machine code (or "
       "bytecode/assembly). Running statements one at a time is the job of an interpreter."),
    _q("easy", PL, "Which data type is most suitable for storing a value that can only be true or false?",
       ["Boolean", "Integer", "Character", "Floating-point"], 0,
       "A Boolean has exactly two values, true and false, which is what conditions and flags need."),
    _q("easy", PL, "Which loop is guaranteed to execute its body at least once because its condition is tested "
                   "after the body?",
       ["for loop", "while loop", "foreach loop", "do-while loop"], 3,
       "In C-like languages, for and while loops check their condition before the first iteration and may run "
       "zero times. A do-while loop checks the condition after the body, so the body always runs once."),
    # ---- Computer Networks (3)
    _q("easy", CN, "Which OSI layer is mainly responsible for logical addressing and routing packets between networks?",
       ["Data Link layer", "Transport layer", "Session layer", "Network layer"], 3,
       "The Network layer (layer 3) uses logical addresses such as IP addresses and routes packets across networks."),
    _q("easy", CN, "Which port number does unencrypted HTTP use by default?",
       ["21", "80", "25", "443"], 1,
       "HTTP uses TCP port 80. Port 443 is HTTPS, 21 is FTP control and 25 is SMTP."),
    _q("easy", CN, "Which system translates a domain name such as example.com into an IP address?",
       ["DHCP", "ARP", "DNS", "SMTP"], 2,
       "The Domain Name System (DNS) maps domain names to IP addresses. DHCP assigns addresses, ARP maps IP to "
       "MAC addresses and SMTP sends email."),
    # ---- Operating Systems (3)
    _q("easy", OS, "What is the primary role of an operating system?",
       ["To manage hardware resources and provide services to application programs",
        "To translate high-level languages into machine code",
        "To design the logical schema of databases",
        "To convert digital data into analog signals"], 0,
       "The OS manages the CPU, memory, storage and devices and offers services such as process management, "
       "file systems and system calls to applications."),
    _q("easy", OS, "In operating systems, what is a process?",
       ["A file stored on disk containing machine code",
        "A program in execution",
        "A region of the hard disk used as virtual memory",
        "A hardware interrupt signal"], 1,
       "A program is a passive file on disk; a process is a program in execution with its own state "
       "(program counter, registers, memory)."),
    _q("easy", OS, "Which CPU scheduling algorithm serves processes strictly in the order in which they arrive?",
       ["Round Robin", "Shortest Job First", "Priority scheduling", "First-Come, First-Served (FCFS)"], 3,
       "FCFS keeps a FIFO ready queue and runs each process in arrival order."),
    # ---- Computer Architecture and Organization (2)
    _q("easy", CA, "Which part of the CPU performs arithmetic operations such as addition and logical operations such as AND?",
       ["Control unit", "Arithmetic Logic Unit (ALU)", "Program counter", "Memory address register"], 1,
       "The ALU carries out arithmetic and logic operations. The control unit directs execution and the program "
       "counter holds the next instruction's address."),
    _q("easy", CA, "Which of the following has the fastest access time?",
       ["Main memory (RAM)", "Solid-state drive", "CPU registers", "L2 cache"], 2,
       "Registers sit inside the CPU and are the fastest storage, followed by cache, RAM and then secondary "
       "storage such as SSDs."),
    # ---- Data Structures and Algorithms (3)
    _q("easy", DSA, "Which data structure follows the Last-In, First-Out (LIFO) principle?",
       ["Stack", "Queue", "Heap", "Graph"], 0,
       "In a stack, the most recently pushed element is the first one popped."),
    _q("easy", DSA, "What is the time complexity of accessing an array element by its index?",
       ["O(n)", "O(log n)", "O(1)", "O(n log n)"], 2,
       "Arrays are contiguous, so the address of element i is computed as base + i * size in constant time."),
    _q("easy", DSA, "Which data structure is typically used to implement breadth-first search (BFS)?",
       ["Stack", "Priority queue", "Hash table", "Queue"], 3,
       "BFS visits vertices level by level, so it needs a FIFO queue. Depth-first search uses a stack."),
    # ---- DBMS (3)
    _q("easy", DBMS, "What is the purpose of a primary key in a relational table?",
       ["To sort the rows of the table alphabetically",
        "To allow every column to contain duplicate values",
        "To uniquely identify each row in the table",
        "To speed up network connections to the database"], 2,
       "A primary key uniquely identifies every row; its values are unique and not NULL."),
    _q("easy", DBMS, "In the relational model, a single row of a table is formally called a:",
       ["Attribute", "Tuple", "Domain", "Relation"], 1,
       "A row is a tuple, a column is an attribute, the set of allowed values is a domain and the table is a relation."),
    _q("easy", DBMS, "What does a foreign key do?",
       ["References a key in another table to enforce referential integrity",
        "Encrypts the values stored in a column",
        "Prevents a table from having a primary key",
        "Automatically removes duplicate rows"], 0,
       "A foreign key refers to a candidate key (usually the primary key) of another table, so that only existing "
       "values can be referenced."),
    # ---- SQL (2)
    _q("easy", SQL, "Which SQL statement is used to retrieve data from a table?",
       ["INSERT", "UPDATE", "DELETE", "SELECT"], 3,
       "SELECT reads rows. INSERT adds rows, UPDATE changes rows and DELETE removes rows."),
    _q("easy", SQL, "Which clause filters individual rows by a condition before any grouping takes place?",
       ["WHERE", "ORDER BY", "GROUP BY", "HAVING"], 0,
       "WHERE filters rows before grouping. HAVING filters groups after aggregation, and ORDER BY only sorts."),
]

MEDIUM = [
    # ---- Programming (4)
    _q("medium", PL, "What does the following Python code print?\n```\nx = 5\nfor i in range(1, 4):\n    x += i\nprint(x)\n```",
       ["9", "10", "11", "12"], 2,
       "range(1, 4) yields 1, 2, 3. The loop adds 1 + 2 + 3 = 6 to 5, giving 11."),
    _q("medium", PL, "What does the following Python code print?\n```\ndef f(n):\n    if n < 2:\n        return n\n"
                     "    return f(n - 1) + f(n - 2)\nprint(f(6))\n```",
       ["5", "8", "13", "21"], 1,
       "This is the Fibonacci function: f(0..6) = 0, 1, 1, 2, 3, 5, 8, so f(6) = 8."),
    _q("medium", PL, "In Python, what is the value of -7 // 2 ?",
       ["-4", "-3", "-3.5", "3"], 0,
       "The // operator is floor division and rounds toward negative infinity: -7 / 2 = -3.5, whose floor is -4. "
       "(C-like languages truncate toward zero and give -3, but Python does not.)"),
    _q("medium", PL, "What does the following Python code print?\n```\na = [1, 2, 3]\nb = a\nb.append(4)\nprint(len(a))\n```",
       ["4", "3", "7", "An error is raised"], 0,
       "b = a does not copy the list; both names refer to the same list object. Appending through b changes "
       "the list seen through a, so its length is 4."),
    # ---- Networks (3)
    _q("medium", CN, "How many usable host addresses are available in an IPv4 /26 subnet?",
       ["30", "64", "126", "62"], 3,
       "A /26 leaves 32 - 26 = 6 host bits, giving 2^6 = 64 addresses. The network and broadcast addresses are "
       "reserved, leaving 62 usable hosts."),
    _q("medium", CN, "A 10 MB file (1 MB = 8 megabits) is sent over a 100 Mbps link. Ignoring propagation delay "
                      "and protocol overhead, how long does transmission take?",
       ["0.08 s", "0.1 s", "0.8 s", "8 s"], 2,
       "10 MB = 80 megabits. Transmission time = size / bandwidth = 80 Mb / 100 Mbps = 0.8 s."),
    _q("medium", CN, "Which sequence of segments correctly shows the TCP three-way handshake?",
       ["SYN, SYN-ACK, ACK", "SYN, ACK, SYN-ACK", "ACK, SYN, SYN-ACK", "SYN, FIN, ACK"], 0,
       "The client sends SYN, the server replies SYN-ACK and the client completes the connection with ACK."),
    # ---- Operating Systems (3)
    _q("medium", OS, "Processes P1, P2 and P3 arrive at time 0 in that order with CPU bursts of 5, 3 and 2 ms. "
                      "Round Robin with a 2 ms quantum is used. What is the average waiting time?",
       ["4.0 ms", "5.67 ms", "6.0 ms", "5.0 ms"], 3,
       "Timeline: P1 0-2, P2 2-4, P3 4-6, P1 6-8, P2 8-9, P1 9-10. Completion times are P1 = 10, P2 = 9, P3 = 6. "
       "Waiting = turnaround - burst = 5, 6 and 4 ms, so the average is 15 / 3 = 5.0 ms."),
    _q("medium", OS, "How many page faults occur when the reference string 1 2 3 4 1 2 5 1 2 3 4 5 is processed "
                      "with 3 frames and FIFO page replacement (all frames initially empty)?",
       ["7", "8", "9", "10"], 2,
       "Faults occur on 1, 2, 3, 4, 1, 2, 5, then 1 and 2 hit, then 3 and 4 fault and the final 5 hits. "
       "That is 9 faults in total."),
    _q("medium", OS, "A counting semaphore S is initialised to 2. Three processes each execute wait(S) once and "
                      "no signal(S) is executed. How many processes are blocked?",
       ["0", "1", "2", "3"], 1,
       "The first two wait operations decrement S from 2 to 0 and proceed. The third finds no unit available "
       "and blocks, so exactly one process is blocked."),
    # ---- Architecture (2)
    _q("medium", CA, "A direct-mapped cache has 128 lines and a 16-byte block size. Memory addresses are 16 bits "
                      "wide. How many bits form the tag?",
       ["7", "5", "4", "3"], 1,
       "A 16-byte block needs 4 offset bits and 128 lines need 7 index bits. Tag = 16 - 4 - 7 = 5 bits."),
    _q("medium", CA, "An ideal 5-stage pipeline (no stalls) executes 100 instructions. How many clock cycles are required?",
       ["104", "100", "105", "500"], 0,
       "The first instruction needs k = 5 cycles and each later one completes one cycle after the previous: "
       "k + (n - 1) = 5 + 99 = 104 cycles."),
    # ---- DSA (3)
    _q("medium", DSA, "The keys 10, 5, 15, 3, 7 are inserted in this order into an empty binary search tree. "
                      "What is the preorder traversal?",
       ["3 5 7 10 15", "10 5 3 7 15", "3 7 5 15 10", "10 5 15 3 7"], 1,
       "10 is the root, 5 and 15 are its children, and 3 and 7 are the children of 5. Preorder visits "
       "root, left subtree, right subtree: 10 5 3 7 15. (3 5 7 10 15 is inorder.)"),
    _q("medium", DSA, "What is the maximum number of elements binary search must examine in a sorted array of 1000 elements?",
       ["8", "9", "10", "500"], 2,
       "Each probe halves the search range. The worst case is floor(log2 n) + 1 = floor(9.97) + 1 = 10, since "
       "2^9 = 512 < 1000 <= 1024 = 2^10."),
    _q("medium", DSA, "A hash table of size 7 uses h(k) = k mod 7 with linear probing. The keys 15, 22, 8 and 29 "
                      "are inserted in that order. In which slot does 29 end up?",
       ["Slot 1", "Slot 2", "Slot 3", "Slot 4"], 3,
       "All four keys hash to slot 1 (15, 22, 8 and 29 all leave remainder 1). 15 takes slot 1, 22 probes to "
       "slot 2, 8 to slot 3 and 29 to slot 4."),
    # ---- DBMS (3)
    _q("medium", DBMS, "A relation R(A, B, C) has primary key A and the functional dependencies A -> B and B -> C. "
                        "Which statement is correct?",
       ["It is in 3NF but not BCNF", "It is in 1NF but not 2NF", "It is in BCNF", "It is in 2NF but not 3NF"], 3,
       "The key is a single attribute, so there are no partial dependencies and R is in 2NF. C depends on the "
       "key only through B (A -> B -> C), a transitive dependency, so R is not in 3NF."),
    _q("medium", DBMS, "A funds transfer debits account A, then the system crashes before account B is credited. "
                        "On recovery the debit is undone. Which ACID property does this illustrate?",
       ["Atomicity", "Consistency", "Isolation", "Durability"], 0,
       "Atomicity means a transaction is all-or-nothing: if it cannot complete, all of its effects are rolled back."),
    _q("medium", DBMS, "How is a many-to-many relationship between STUDENT and COURSE represented in the relational model?",
       ["Add a foreign key column to STUDENT only",
        "Merge STUDENT and COURSE into one table",
        "Create a separate relation holding foreign keys to both STUDENT and COURSE",
        "Store a list of course IDs in one column of STUDENT"], 2,
       "A junction (associative) table with a foreign key to each side represents the relationship. Storing "
       "lists in one column would violate first normal form."),
    # ---- SQL (2)
    _q("medium", SQL, "Table Emp(name, dept, salary) holds: (A, IT, 50), (B, IT, 70), (C, HR, 60), (D, HR, 40), "
                      "(E, HR, 50). What does this query return?\n```\nSELECT dept, COUNT(*)\nFROM Emp\n"
                      "GROUP BY dept\nHAVING AVG(salary) > 55;\n```",
       ["No rows", "Two rows: (IT, 2) and (HR, 3)", "One row: (HR, 3)", "One row: (IT, 2)"], 3,
       "IT averages (50 + 70) / 2 = 60 and HR averages (60 + 40 + 50) / 3 = 50. Only IT satisfies "
       "AVG(salary) > 55, and it has 2 rows, so the result is (IT, 2)."),
    _q("medium", SQL, "Table A has ids 1, 2, 3 and table B has ids 2, 3, 4 (ids are unique in each). "
                      "How many rows does this query return?\n```\nSELECT * FROM A LEFT JOIN B ON A.id = B.id;\n```",
       ["2", "3", "4", "6"], 1,
       "A LEFT JOIN keeps every row of A. Ids 2 and 3 match one row in B and id 1 is kept with NULLs, "
       "giving 3 rows."),
]

HARD = [
    # ---- Programming (4)
    _q("hard", PL, "What is the time complexity of this code in terms of n?\n```\ncount = 0\ni = 1\nwhile i < n:\n"
                   "    for j in range(i):\n        count += 1\n    i *= 2\n```",
       ["O(log n)", "O(n)", "O(n log n)", "O(n^2)"], 1,
       "The inner loop runs i times for i = 1, 2, 4, ... while i < n. That geometric series sums to less than "
       "2n, so the total work is Theta(n), even though the outer loop runs about log n times."),
    _q("hard", PL, "What does the following Python code print?\n```\ndef add(x, lst=[]):\n    lst.append(x)\n"
                   "    return lst\nadd(1)\nadd(2)\nprint(add(3))\n```",
       ["[3]", "[1, 2]", "[1, 2, 3]", "TypeError"], 2,
       "A default argument is evaluated once, when the function is defined, so every call without lst shares the "
       "same list object. The three calls append 1, 2 and 3 to it."),
    _q("hard", PL, "What is the value of r after this C code runs?\n```\nint a = 5, b = 0;\n"
                   "int r = ((b != 0) && (a / b > 1)) ? 1 : 2;\n```",
       ["Compilation fails",
        "r is 1",
        "The behaviour is undefined because a / b divides by zero",
        "r is 2, because the right operand of && is never evaluated"], 3,
       "In C, && short-circuits: b != 0 is false, so a / b is never evaluated and no division by zero happens. "
       "The condition is false and the conditional expression yields 2."),
    _q("hard", PL, "What does the following Python code print?\n```\nx = 10\ndef f():\n    return x\ndef g():\n"
                   "    x = 20\n    return f()\nprint(g(), x)\n```",
       ["10 10", "20 10", "20 20", "10 20"], 0,
       "Python uses lexical scoping. In g, x = 20 creates a new local variable. f looks up x in the scope where "
       "it was defined (global), so f() and g() return 10, and the global x is still 10. Under dynamic scoping "
       "f would have seen g's x."),
    # ---- Networks (3)
    _q("hard", CN, "A host has the address 172.16.37.200/20. What is its network address?",
       ["172.16.16.0", "172.16.37.0", "172.16.32.0", "172.16.40.0"], 2,
       "A /20 mask is 255.255.240.0. The third octet is 37 AND 240 = 32 (00100101 AND 11110000 = 00100000), so the "
       "network is 172.16.32.0 (broadcast 172.16.47.255)."),
    _q("hard", CN, "A TCP sender uses a fixed window of 64 KB (1 KB = 1024 bytes) on a 1 Gbps link with an RTT of "
                   "100 ms. Ignoring overhead, what is the maximum throughput?",
       ["0.52 Mbps", "52.4 Mbps", "524 Mbps", "5.24 Mbps"], 3,
       "Throughput is limited to window / RTT. 64 KB = 65,536 bytes = 524,288 bits; 524,288 / 0.1 s = 5,242,880 bit/s, "
       "about 5.24 Mbps, far below the 1 Gbps link capacity. The sender is window-limited."),
    _q("hard", CN, "A TCP Reno sender with cwnd = 16 MSS receives three duplicate ACKs. After fast retransmit and "
                   "fast recovery complete, what are ssthresh and cwnd?",
       ["ssthresh = 8 MSS, cwnd = 8 MSS",
        "ssthresh = 8 MSS, cwnd = 1 MSS",
        "ssthresh = 16 MSS, cwnd = 8 MSS",
        "ssthresh = 4 MSS, cwnd = 1 MSS"], 0,
       "On three duplicate ACKs Reno halves the window: ssthresh = cwnd / 2 = 8 MSS. During fast recovery cwnd is "
       "ssthresh + 3, and when the new ACK arrives it deflates to ssthresh, so cwnd = 8 MSS. Only a timeout "
       "resets cwnd to 1 MSS."),
    # ---- Operating Systems (3)
    _q("hard", OS, "One resource type has 10 identical units. Allocations: P0 = 2, P1 = 3, P2 = 3 (2 units free). "
                   "Maximum demands: P0 = 7, P1 = 6, P2 = 4. Which sequence is a safe sequence?",
       ["P0, P1, P2", "P1, P2, P0", "P0, P2, P1", "P2, P1, P0"], 3,
       "Remaining need = Max - Allocation: P0 = 5, P1 = 3, P2 = 1. With 2 units free only P2 can start. When P2 "
       "finishes, 5 units are free; P1 (need 3) can finish, leaving 8 free, and P0 (need 5) then finishes. "
       "Sequences starting with P0 or P1 fail because their need exceeds the 2 free units."),
    _q("hard", OS, "Memory access takes 100 ns, the page-fault rate is 0.001 and servicing a page fault takes 8 ms. "
                   "What is the effective access time?",
       ["100.1 ns", "800 ns", "8,099.9 ns (about 8.1 microseconds)", "8,000,100 ns"], 2,
       "EAT = (1 - p) * 100 ns + p * 8,000,000 ns = 99.9 + 8,000 = 8,099.9 ns. Even a tiny fault rate slows "
       "memory access by a factor of about 80."),
    _q("hard", OS, "A low-priority task L holds a lock needed by a high-priority task H. A medium-priority task M "
                   "becomes ready and preempts L, so H stays blocked. What is this problem and its standard remedy?",
       ["Deadlock; resource ordering is the standard remedy",
        "Priority inversion; priority inheritance is the standard remedy",
        "Thrashing; the working-set model is the standard remedy",
        "Convoy effect; Shortest-Job-First is the standard remedy"], 1,
       "H is effectively delayed by the lower-priority M: priority inversion. With priority inheritance, L "
       "temporarily runs at H's priority while it holds the lock, so M cannot preempt it."),
    # ---- Architecture (2)
    _q("hard", CA, "L1 hit time is 1 ns with a 10% miss rate. L2 hit time is 10 ns with a 20% local miss rate. "
                   "Main memory takes 100 ns. What is the average memory access time (AMAT)?",
       ["5 ns", "3 ns", "4 ns", "12 ns"], 2,
       "AMAT = L1 hit + L1 miss rate * (L2 hit + L2 local miss rate * memory) = 1 + 0.1 * (10 + 0.2 * 100) "
       "= 1 + 0.1 * 30 = 4 ns."),
    _q("hard", CA, "A non-pipelined processor needs 5 ns per instruction. A 5-stage pipelined version has a 1 ns "
                   "clock cycle but hazards raise the average CPI to 1.4. What is the speedup over the "
                   "non-pipelined processor?",
       ["1.40", "3.57", "5.00", "7.14"], 1,
       "Pipelined time per instruction = CPI * cycle time = 1.4 ns. Speedup = 5 ns / 1.4 ns, about 3.57, "
       "below the ideal 5 because of stalls."),
    # ---- DSA (3)
    _q("hard", DSA, "What is the value of this postfix expression?\n6 2 3 + - 3 8 2 / + *",
       ["-1", "7", "12", "21"], 1,
       "Using a stack: 2 3 + = 5; 6 5 - = 1; 8 2 / = 4; 3 4 + = 7; 1 7 * = 7."),
    _q("hard", DSA, "What is the asymptotic solution of the recurrence T(n) = 3T(n/2) + n?",
       ["Theta(n)", "Theta(n log n)", "Theta(n^(log2 3))", "Theta(n^2)"], 2,
       "Master theorem: a = 3, b = 2, f(n) = n. Since n^(log2 3) (about n^1.585) grows faster than n, case 1 applies "
       "and T(n) = Theta(n^(log2 3))."),
    _q("hard", DSA, "An undirected graph has edges A-B (4), A-C (1), C-B (2), B-D (1) and C-D (5). What is the "
                    "shortest-path distance from A to D?",
       ["4", "5", "6", "7"], 0,
       "Dijkstra from A: C = 1, B = min(4, 1 + 2) = 3, D = min(3 + 1, 1 + 5) = 4. The shortest path is "
       "A-C-B-D with length 4."),
    # ---- DBMS (3)
    _q("hard", DBMS, "Relation R(A, B, C, D, E) has the functional dependencies AB -> C, C -> D and D -> A. "
                     "How many candidate keys does R have?",
       ["2", "3", "4", "5"], 1,
       "B and E never appear on a right-hand side, so every key contains B and E. Adding any one of A, C or D "
       "yields a closure containing every attribute: {A,B,E}+, {C,B,E}+ and {D,B,E}+ are all of R, and BE alone "
       "is not. Hence three candidate keys: ABE, BCE and BDE."),
    _q("hard", DBMS, "Schedule S: R1(A), W2(A), R2(B), W1(B), where T1 = R(A), W(B) and T2 = W(A), R(B). "
                     "Is S conflict-serializable?",
       ["No, because the precedence graph contains a cycle",
        "Yes, it is equivalent to the serial order T1 then T2",
        "Yes, it is equivalent to the serial order T2 then T1",
        "No, because T1 and T2 both access the same data item"], 0,
       "R1(A) before W2(A) gives the edge T1 -> T2. R2(B) before W1(B) gives T2 -> T1. The cycle means S is not "
       "conflict-serializable. Sharing data items alone does not make a schedule non-serializable."),
    _q("hard", DBMS, "A B+ tree uses 1024-byte nodes, 8-byte keys and 8-byte pointers (ignore node headers). "
                     "What is the maximum number of keys in an internal node?",
       ["64", "31", "127", "63"], 3,
       "An internal node with n pointers has n - 1 keys: 8n + 8(n - 1) <= 1024 gives n <= 64.5, so n = 64 "
       "pointers and 63 keys."),
    # ---- SQL (2)
    _q("hard", SQL, "Table T has a column x with the values 10, 20, NULL, 30. What does this query return?\n```\n"
                    "SELECT COUNT(*), COUNT(x), AVG(x) FROM T;\n```",
       ["4, 4, 15", "3, 3, 20", "4, 3, 15", "4, 3, 20"], 3,
       "COUNT(*) counts rows (4). COUNT(x) and AVG(x) ignore NULLs: COUNT(x) = 3 and AVG(x) = 60 / 3 = 20."),
    _q("hard", SQL, "Table A has ids 1, 2, 3, 4 and table B has ids 2, 4 and NULL. What does this query return?\n```\n"
                    "SELECT id FROM A WHERE id NOT IN (SELECT id FROM B);\n```",
       ["It returns no rows",
        "It returns ids 1 and 3",
        "It returns ids 1, 2, 3 and 4",
        "It raises an error because the subquery contains NULL"], 0,
       "x NOT IN (2, 4, NULL) expands to x <> 2 AND x <> 4 AND x <> NULL. The last comparison is UNKNOWN, so no "
       "row evaluates to TRUE and none is returned. Without the NULL the result would be 1 and 3."),
]

QUESTIONS = EASY + MEDIUM + HARD
