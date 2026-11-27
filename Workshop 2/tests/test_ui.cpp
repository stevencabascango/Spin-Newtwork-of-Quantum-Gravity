#include "Graphics/HUD.hpp"
#include <iostream>
#include <stdexcept>
#define CHECK(x) do {if(!(x))throw std::runtime_error("Failed: " #x);}while(false)
int main(){
    snl::SimulationController s;snl::HUD hud;s.loadGrid();
    CHECK(hud.click({50,145},s));CHECK(s.tool==snl::Tool::Add);
    CHECK(hud.click({50,180},s));CHECK(s.tool==snl::Tool::Connect);
    CHECK(hud.click({50,215},s));CHECK(s.tool==snl::Tool::Delete);
    CHECK(hud.click({50,115},s));CHECK(s.tool==snl::Tool::Select);
    CHECK(hud.click({50,248},s));CHECK(s.paused);
    s.selected=1;CHECK(hud.click({50,280},s));CHECK(s.graph.findVertex(1)->pinned);
    const auto before=s.metrics();CHECK(hud.click({50,315},s));CHECK(s.metrics().vertices==before.vertices+1);
    CHECK(hud.click({50,355},s));CHECK(s.metrics().vertices==before.vertices);
    CHECK(hud.click({200,355},s));CHECK(s.metrics().vertices==before.vertices+1);
    CHECK(!hud.click({500,350},s));
    s.showPanel=false;const auto mode=s.tool;CHECK(!hud.click({50,180},s));CHECK(s.tool==mode);
    std::cout<<"PASS: SFML HUD button dispatch: tools, pause, pin, refine, undo/redo, outside clicks and hidden panel. No display required.\n";
}
