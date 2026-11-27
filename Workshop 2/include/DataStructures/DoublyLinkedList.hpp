#pragma once
#include <cstddef>
#include <memory>
#include <stdexcept>
#include <utility>
namespace snl {
// next owns the chain. previous, tail and current are non-owning observers.
template<class T> class DoublyLinkedList {
    struct Node {
        T value;
        std::unique_ptr<Node> next;
        Node* previous=nullptr;
        explicit Node(T v):value(std::move(v)){}
    };
    std::unique_ptr<Node> head_;
    Node* tail_=nullptr;
    Node* current_=nullptr;
    std::size_t size_=0;
    static void destroy(std::unique_ptr<Node> chain) noexcept {
        while(chain){auto next=std::move(chain->next);chain=std::move(next);}
    }
    void append(std::unique_ptr<Node> n) noexcept {
        n->previous=tail_;
        auto* raw=n.get();
        if(tail_)tail_->next=std::move(n);else head_=std::move(n);
        tail_=current_=raw;++size_;
    }
public:
    DoublyLinkedList()=default;
    ~DoublyLinkedList(){clear();}
    DoublyLinkedList(const DoublyLinkedList& other){
        DoublyLinkedList tmp;
        for(auto* n=other.head_.get();n;n=n->next.get())tmp.pushBack(n->value);
        tmp.current_=tmp.head_.get();
        for(std::size_t i=0;i<other.currentIndex();++i)tmp.next();
        swap(tmp);
    }
    DoublyLinkedList& operator=(const DoublyLinkedList& other){if(this!=&other){DoublyLinkedList tmp(other);swap(tmp);}return *this;}
    DoublyLinkedList(DoublyLinkedList&& other)noexcept{swap(other);}
    DoublyLinkedList& operator=(DoublyLinkedList&& other)noexcept{if(this!=&other){clear();swap(other);}return *this;}
    void swap(DoublyLinkedList& other)noexcept{
        head_.swap(other.head_);std::swap(tail_,other.tail_);std::swap(current_,other.current_);std::swap(size_,other.size_);
    }
    void pushBack(T value){append(std::make_unique<Node>(std::move(value)));}
    // Allocate before deleting a redo branch, so failure preserves existing states.
    void appendAfterCurrent(T value){auto n=std::make_unique<Node>(std::move(value));eraseAfterCurrent();append(std::move(n));}
    bool popBack()noexcept{
        if(!tail_)return false;
        auto* previous=tail_->previous;
        if(current_==tail_)current_=previous;
        if(previous)previous->next.reset();else head_.reset();
        tail_=previous;--size_;return true;
    }
    bool popFront()noexcept{
        if(!head_)return false;
        auto old=std::move(head_);head_=std::move(old->next);
        if(current_==old.get())current_=head_.get();
        if(head_)head_->previous=nullptr;else tail_=current_=nullptr;
        --size_;return true;
    }
    void eraseAfterCurrent()noexcept{
        if(!current_){clear();return;}
        auto removed=std::move(current_->next);
        for(auto* n=removed.get();n;n=n->next.get())--size_;
        destroy(std::move(removed));tail_=current_;
    }
    bool next()noexcept{if(!canNext())return false;current_=current_->next.get();return true;}
    bool previous()noexcept{if(!canPrevious())return false;current_=current_->previous;return true;}
    bool canNext()const noexcept{return current_&&current_->next;}
    bool canPrevious()const noexcept{return current_&&current_->previous;}
    T& current(){if(!current_)throw std::out_of_range("Empty list");return current_->value;}
    const T& current()const{if(!current_)throw std::out_of_range("Empty list");return current_->value;}
    T& front(){if(!head_)throw std::out_of_range("Empty list");return head_->value;}
    const T& front()const{if(!head_)throw std::out_of_range("Empty list");return head_->value;}
    T& back(){if(!tail_)throw std::out_of_range("Empty list");return tail_->value;}
    const T& back()const{if(!tail_)throw std::out_of_range("Empty list");return tail_->value;}
    std::size_t currentIndex()const noexcept{std::size_t index=0;for(auto* n=head_.get();n&&n!=current_;n=n->next.get())++index;return index;}
    std::size_t size()const noexcept{return size_;}
    bool empty()const noexcept{return size_==0;}
    void clear()noexcept{destroy(std::move(head_));tail_=current_=nullptr;size_=0;}
};
}
