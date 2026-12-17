MOCK_STUDENTS = [
    {"id": 1, "name": "Арман Тестов", "email": "arman@example.com", "groups": [{"group": "G900", "course": "java"}]},
    {"id": 2, "name": "Дана Примерова", "email": "dana@example.com", "groups": [{"group": "F900", "course": "go"}]},
    {"id": 3, "name": "Тимур Образцов", "email": "timur@example.com", "groups": [{"group": "G900", "course": "java"}]},
]

MOCK_TASKS = {
    101: {
        "title": "Сумма массива",
        "course": "Java Developer",
        "lesson": "Массивы",
        "language": "JAVA",
        "requirements": "Напишите метод sum, который возвращает сумму всех элементов массива int.",
        "starter_code": "public class Main {\n    static int sum(int[] numbers) {\n    }\n}",
    },
    201: {
        "title": "Счётчик слов",
        "course": "Golang Developer",
        "lesson": "Map",
        "language": "GO",
        "requirements": "Посчитайте, сколько раз каждое слово встречается в строке, и верните map[string]int.",
        "starter_code": "func countWords(text string) map[string]int {\n}",
    },
}

MOCK_ATTEMPTS = {
    (3, 101): {
        "accepted": True,
        "code": (
            "static int sum(int[] numbers) {\n    int result = 0;\n"
            "    for (int number : numbers) {\n        result += number;\n    }\n    return result;\n}"
        ),
        "check_output": "",
    },
    (3, 201): {
        "accepted": True,
        "code": (
            "func countWords(text string) map[string]int {\n    counts := make(map[string]int)\n"
            "    for _, word := range strings.Fields(text) {\n        counts[word]++\n    }\n    return counts\n}"
        ),
        "check_output": "",
    },
    (1, 101): {
        "accepted": False,
        "code": (
            "static int sum(int[] numbers) {\n    int result = 0;\n"
            "    for (int i = 0; i <= numbers.length; i++) {\n        result += numbers[i];\n    }\n    return result;\n}"
        ),
        "check_output": "java.lang.ArrayIndexOutOfBoundsException: Index 3 out of bounds for length 3",
    },
    (2, 201): {
        "accepted": False,
        "code": "func countWords(text string) map[string]int {\n    var m map[string]int\n    m[text]++\n    return m\n}",
        "check_output": "panic: assignment to entry in nil map",
    },
}
