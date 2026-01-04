# Makefile for C++ components (optional)

CXX = g++
CXXFLAGS = -std=c++17 -O3 -Wall -Wextra
INCLUDES = -I/usr/include/eigen3
TARGET = crash_parser
SRC = parser/cpp_parser.cpp

all: $(TARGET)

$(TARGET): $(SRC)
	$(CXX) $(CXXFLAGS) $(INCLUDES) $(SRC) -o $(TARGET)

test: $(TARGET)
	./$(TARGET) data/crash_logs.txt

clean:
	rm -f $(TARGET)

install-deps:
	@echo "Installing Eigen library..."
	@if [ "$(shell uname)" = "Darwin" ]; then \
		brew install eigen; \
	elif [ "$(shell uname)" = "Linux" ]; then \
		sudo apt-get install -y libeigen3-dev; \
	else \
		echo "Unsupported OS. Please install Eigen manually."; \
	fi

.PHONY: all test clean install-deps
