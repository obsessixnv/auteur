CXX ?= g++
PKG := sdl2 epoxy egl libpng
CXXFLAGS := -std=c++20 -Wall -Wextra -Wno-missing-field-initializers -Wno-misleading-indentation -Wno-unused-parameter -fno-math-errno $(shell pkg-config --cflags $(PKG))
LIBS := $(shell pkg-config --libs $(PKG))
SOURCES := toll.cpp $(wildcard *.hpp)

toll: $(SOURCES)
	$(CXX) $(CXXFLAGS) -O2 -o $@ toll.cpp $(LIBS)
dev: $(SOURCES)
	$(CXX) $(CXXFLAGS) -O1 -o $@ toll.cpp $(LIBS)

clean:
	rm -f toll dev
.PHONY: clean
