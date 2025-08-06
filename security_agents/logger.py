import logging

# Function to setup logger
def setup_logger(name):
    """
    Sets up a logger that can be used by any component in the project.
    :param name: The name of the logger, typically the name of the class or module.
    :return: Logger instance
    """
    logger = logging.getLogger(name)
    logger.setLevel(logging.DEBUG)  # Set log level to DEBUG (or any other level as needed)

    # Create a console handler and set the level to DEBUG
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)

    # Create a file handler to store logs in a file (optional)
    file_handler = logging.FileHandler('project.log')
    file_handler.setLevel(logging.INFO)  # Log to file with INFO level or higher

    # Create a log formatter
    formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    console_handler.setFormatter(formatter)
    file_handler.setFormatter(formatter)

    # Add the handlers to the logger
    logger.addHandler(console_handler)
    logger.addHandler(file_handler)

    return logger