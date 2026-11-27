#include "DataStructures/DoublyLinkedList.hpp"
#include <iostream>
#include <stdexcept>
#define CHECK(x) do {if(!(x))throw std::runtime_error("Failed: " #x);}while(false)
int main(){
    snl::DoublyLinkedList<int> list;CHECK(!list.next());CHECK(!list.previous());CHECK(!list.popBack());CHECK(!list.popFront());
    bool rejected=false;try{list.front();}catch(const std::out_of_range&){rejected=true;}CHECK(rejected);
    for(int i=0;i<20;++i)list.pushBack(i);
    CHECK(list.front()==0);CHECK(list.back()==19);CHECK(list.current()==19);
    for(int i=18;i>=0;--i){CHECK(list.previous());CHECK(list.current()==i);}CHECK(!list.previous());
    for(int i=1;i<20;++i){CHECK(list.next());CHECK(list.current()==i);}CHECK(!list.next());
    CHECK(list.previous());auto copy=list;CHECK(copy.current()==18);copy.current()=100;CHECK(list.current()==18);
    copy.eraseAfterCurrent();CHECK(copy.size()==19);CHECK(copy.back()==100);copy.appendAfterCurrent(44);CHECK(copy.back()==44);
    CHECK(copy.popFront());CHECK(copy.front()==1);CHECK(copy.popBack());CHECK(copy.current()==100);
    auto moved=std::move(copy);CHECK(copy.empty());copy.pushBack(8);CHECK(copy.current()==8);
    snl::DoublyLinkedList<int> assigned;assigned=moved;CHECK(assigned.current()==100);assigned=std::move(moved);CHECK(moved.empty());
    assigned.clear();assigned.pushBack(42);CHECK(assigned.popBack());CHECK(assigned.empty());assigned.pushBack(3);CHECK(assigned.popFront());CHECK(assigned.empty());
    snl::DoublyLinkedList<int> longChain;for(int i=0;i<100000;++i)longChain.pushBack(i);longChain.clear();CHECK(longChain.empty());
    std::cout<<"PASS: doubly linked traversal, front/back, pop head/tail, cursor, future erase, deep copy/move and iterative destruction of 100000 nodes.\n";
}
