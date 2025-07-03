from ..test_abc import *


class EmptyTest(AbstractTestClass):
    def execute_test(self):
        add_info_message(f"{'='*30}New Test Case{'='*30}")
        self.data_generator.get_next_test_data()
        return TestStatus.TEST_PASSED
