comp:
	g++ -std=c++17 main.cpp -o main $$(sdl2-config --cflags --libs)

run: comp
	./main
