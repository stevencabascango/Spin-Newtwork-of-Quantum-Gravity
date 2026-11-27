#include "Graphics/HUD.hpp"
#include <iomanip>
#include <sstream>
namespace snl {
namespace {
std::string number(double value){std::ostringstream out;out<<std::fixed<<std::setprecision(2)<<value;return out.str();}
void text(sf::RenderTarget& target,const sf::Font& font,const std::string& value,float x,float y,unsigned size=13,sf::Color color=sf::Color(176,196,206)){
    sf::Text label(value,font,size);label.setPosition(x,y);label.setFillColor(color);target.draw(label);
}
void button(sf::RenderTarget& target,const sf::Font& font,const std::string& label,float y,bool active=false,float x=20,float width=270,bool enabled=true){
    sf::RectangleShape rectangle({width,28});rectangle.setPosition(x,y);
    rectangle.setFillColor(active?sf::Color(45,65,43):sf::Color(24,35,43));
    rectangle.setOutlineColor(active?sf::Color(196,245,126):sf::Color(40,52,61));rectangle.setOutlineThickness(1);
    target.draw(rectangle);text(target,font,label,x+9,y+5,12,enabled?sf::Color(176,196,206):sf::Color(72,85,95));
}
}
void HUD::draw(sf::RenderTarget& target,const SimulationController& s,const sf::Font& font,double fps)const{
    const float origin=s.showPanel?width+20:20;
    text(target,font,s.message,origin,15,13);
    text(target,font,(s.paused?"PAUSADA":"ACTIVA")+std::string(" | FPS ")+number(fps)+" | fisica "+number(s.physicsMilliseconds)+" ms/paso | H: panel",origin,float(target.getSize().y)-28,12);
    if(!s.showPanel)return;
    sf::RectangleShape panel({width,float(target.getSize().y)});panel.setFillColor({17,25,32});target.draw(panel);
    text(target,font,"SPIN NETWORK",20,15,22,sf::Color(196,245,126));
    text(target,font,"LABORATORY / WORKSHOP 2",20,45,12);
    text(target,font,"PRODUCTO FINAL - C++ / SFML",20,70,11);
    button(target,font,"Seleccionar nodo o arista [S]",100,s.tool==Tool::Select);
    button(target,font,"Agregar vertice [A]",134,s.tool==Tool::Add);
    button(target,font,"Conectar dos vertices [C]",168,s.tool==Tool::Connect);
    button(target,font,"Eliminar nodo o arista [D]",202,s.tool==Tool::Delete);
    button(target,font,s.paused?"Reanudar [Space]":"Pausar [Space]",236);
    button(target,font,"Fijar / liberar seleccionado [P]",270);
    button(target,font,"Refinar arista seleccionada [F]",304);
    button(target,font,"Undo [Left]",342,false,20,130,s.history().canUndo());
    button(target,font,"Redo [Right]",342,false,160,130,s.history().canRedo());
    const auto& m=s.metrics();
    text(target,font,"Vertices: "+std::to_string(m.vertices)+"    Aristas: "+std::to_string(m.edges),20,391);
    text(target,font,"Componentes / beta_0: "+std::to_string(m.beta0),20,416);
    text(target,font,"Ciclos / beta_1: "+std::to_string(m.beta1),20,441);
    text(target,font,"Euler: "+std::to_string(m.euler)+"    Grado medio: "+number(m.averageDegree),20,466,12);
    text(target,font,m.eulerIdentity()?"V-E = beta_0-beta_1  [OK]":"ERROR: identidad Euler",20,491,12,sf::Color(196,245,126));
    if(s.selected){const auto* v=s.graph.findVertex(*s.selected);if(v)text(target,font,"ID "+std::to_string(v->id)+" | grado "+std::to_string(v->edges.size())+" | "+(v->pinned?"fijo":"libre"),20,527,12);}
    else if(s.selectedEdge)text(target,font,"Arista "+std::to_string(s.selectedEdge->first)+" - "+std::to_string(s.selectedEdge->second),20,527,12);
    else text(target,font,"Selecciona un nodo o una arista.",20,527,12);
    text(target,font,"Resorte: "+number(s.params.spring)+"  [ / ]",20,560,12);
    text(target,font,"Repulsion: "+number(s.params.repulsion)+"  Up/Down",20,584,12);
    text(target,font,"Amortiguamiento: "+number(s.params.damping)+"  , / .",20,608,12);
    text(target,font,"Longitud natural: "+number(s.params.restLength)+"  - / =",20,632,12);
    text(target,font,"Paso fijo: 1/120 s",20,656,12);
    text(target,font,"Historial: "+std::to_string(s.history().position())+" / "+std::to_string(s.history().size())+"  (max. 100)",20,687,12);
    text(target,font,"1/2: redes 20/100 | R: posiciones",20,715,11);
    text(target,font,"Delete: borrar | Z: encuadrar | Esc: salir",20,736,10);
}
bool HUD::click(sf::Vector2i pixel,SimulationController& s)const{
    if(!s.showPanel||pixel.x<0||pixel.x>=width)return false;
    if(pixel.x<20||pixel.x>290)return true;
    const int y=pixel.y;
    if(y>=100&&y<=128)s.setTool(Tool::Select);
    else if(y>=134&&y<=162)s.setTool(Tool::Add);
    else if(y>=168&&y<=196)s.setTool(Tool::Connect);
    else if(y>=202&&y<=230)s.setTool(Tool::Delete);
    else if(y>=236&&y<=264)s.togglePause();
    else if(y>=270&&y<=298)s.togglePin();
    else if(y>=304&&y<=332)s.refineSelected();
    else if(y>=342&&y<=370){if(pixel.x<=150)s.undo();else if(pixel.x>=160)s.redo();}
    return true;
}
}
